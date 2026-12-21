#!/usr/bin/env python3
"""Resolve and extract graviteeio/am-management-api from Docker Hub.

The image is a multi-arch OCI index. Every manifest body is hashed and compared
with the registry Docker-Content-Digest, and each layer blob is hashed against
the digest listed in the manifest.

    extract_image.py resolve <version> [sha256:...]
    extract_image.py extract <sha256:...> <destination>

`resolve` prints the index digest for the tag. Pass an expected digest to
refuse a tag that no longer points at that image. `extract` downloads that
exact index, then the linux layers for this machine.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import tarfile
import tempfile
import urllib.error
import urllib.request

REPO = "graviteeio/am-management-api"
REGISTRY = "https://registry-1.docker.io"
ACCEPT_INDEX = ", ".join(
    [
        "application/vnd.oci.image.index.v1+json",
        "application/vnd.docker.distribution.manifest.list.v2+json",
        "application/vnd.oci.image.manifest.v1+json",
        "application/vnd.docker.distribution.manifest.v2+json",
    ]
)
ACCEPT_MANIFEST = ", ".join(
    [
        "application/vnd.oci.image.manifest.v1+json",
        "application/vnd.docker.distribution.manifest.v2+json",
    ]
)
ARCH = {
    "x86_64": "amd64",
    "amd64": "amd64",
    "aarch64": "arm64",
    "arm64": "arm64",
}


def fail(message: str) -> None:
    print(f"extract_image.py: {message}", file=sys.stderr)
    raise SystemExit(1)


def token() -> str:
    url = (
        "https://auth.docker.io/token"
        f"?service=registry.docker.io&scope=repository:{REPO}:pull"
    )
    with urllib.request.urlopen(url, timeout=60) as response:
        payload = json.load(response)
    value = payload.get("token")
    if not isinstance(value, str) or not value:
        fail("Docker Hub did not return a pull token")
    return value


def fetch_manifest(ref: str, auth: str, accept: str) -> tuple[bytes, str]:
    request = urllib.request.Request(
        f"{REGISTRY}/v2/{REPO}/manifests/{ref}",
        headers={"Authorization": f"Bearer {auth}", "Accept": accept},
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            body = response.read()
            header = response.headers.get("Docker-Content-Digest")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:300]
        fail(f"GET manifests/{ref} returned HTTP {exc.code}: {detail}")
    actual = "sha256:" + hashlib.sha256(body).hexdigest()
    if header and header != actual:
        fail(f"manifest {ref} Docker-Content-Digest is {header}, body hashes to {actual}")
    if ref.startswith("sha256:") and ref != actual:
        fail(f"manifest {ref} body hashes to {actual}")
    return body, actual


def load_manifest(ref: str, auth: str, accept: str) -> tuple[dict, str]:
    body, digest = fetch_manifest(ref, auth, accept)
    try:
        parsed = json.loads(body)
    except json.JSONDecodeError as exc:
        fail(f"manifest {ref} is not JSON: {exc}")
    if not isinstance(parsed, dict):
        fail(f"manifest {ref} is not a JSON object")
    return parsed, digest


def platform_manifest(index: dict, auth: str, version: str) -> dict:
    if "layers" in index:
        return index
    manifests = index.get("manifests") or []
    arch = os.environ.get("OPENAPI_IMAGE_ARCH") or ARCH.get(os.uname().machine)
    if not arch:
        fail(f"unsupported machine architecture {os.uname().machine}")
    for item in manifests:
        platform = item.get("platform") or {}
        if platform.get("os") != "linux" or platform.get("architecture") != arch:
            continue
        digest = item.get("digest")
        if not isinstance(digest, str) or not digest.startswith("sha256:"):
            fail("platform manifest has no sha256 digest")
        manifest, actual = load_manifest(digest, auth, ACCEPT_MANIFEST)
        if actual != digest:
            fail(f"platform manifest {digest} body hashes to {actual}")
        print(f"linux/{arch} manifest {actual}", file=sys.stderr)
        return manifest
    fail(f"graviteeio/am-management-api:{version} has no linux/{arch} image")


class _RejectRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Surface the redirect so the caller can drop Authorization. The default
        # handler copies that header onto Docker Hub's pre-signed S3 URL, and
        # S3 rejects the request.
        raise urllib.error.HTTPError(req.full_url, code, msg, headers, fp)


def download_blob(auth: str, digest: str, dest) -> None:
    algo, _, hexdigest = digest.partition(":")
    if algo != "sha256" or not hexdigest:
        fail(f"unsupported blob digest {digest}")
    opener = urllib.request.build_opener(_RejectRedirect)
    url = f"{REGISTRY}/v2/{REPO}/blobs/{digest}"
    headers = {"Authorization": f"Bearer {auth}"}
    digest_hash = hashlib.sha256()
    for _ in range(5):
        request = urllib.request.Request(url, headers=headers)
        try:
            response = opener.open(request, timeout=300)
        except urllib.error.HTTPError as exc:
            if exc.code in (301, 302, 303, 307, 308):
                location = exc.headers.get("Location")
                if not location:
                    fail(f"blob {digest} redirect {exc.code} has no Location")
                url = urllib.request.urljoin(exc.url or url, location)
                headers = {}
                continue
            fail(f"blob {digest} returned HTTP {exc.code}")
        try:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                digest_hash.update(chunk)
                dest.write(chunk)
        finally:
            response.close()
        break
    else:
        fail(f"blob {digest} exceeded redirect limit")
    actual = digest_hash.hexdigest()
    if actual != hexdigest:
        fail(f"blob {digest} checksum mismatch ({actual})")


def extract_layer(blob_path: str, root: str) -> None:
    with tarfile.open(blob_path, mode="r:gz") as archive:
        for member in archive.getmembers():
            name = member.name
            if name.startswith("/") or ".." in name.split("/"):
                fail(f"refusing to extract unsafe path {name}")
            base = os.path.basename(name)
            parent = os.path.dirname(name)
            if base == ".wh..wh..opq":
                target = os.path.join(root, parent)
                if os.path.isdir(target):
                    for child in os.listdir(target):
                        remove(os.path.join(target, child))
                continue
            if base.startswith(".wh."):
                remove(os.path.join(root, parent, base[4:]))
                continue
            try:
                archive.extract(member, root, filter=extraction_filter)
            except (tarfile.AbsoluteLinkError, tarfile.LinkOutsideDestinationError, tarfile.SpecialFileError):
                continue


def extraction_filter(member: tarfile.TarInfo, dest_path: str):
    try:
        return tarfile.data_filter(member, dest_path)
    except (tarfile.AbsoluteLinkError, tarfile.LinkOutsideDestinationError, tarfile.SpecialFileError):
        # Alpine base layers symlink common tools to absolute paths such as
        # /bin/busybox. The Management API jars and JRE are regular files.
        return None


def remove(path: str) -> None:
    if os.path.islink(path) or os.path.isfile(path):
        os.remove(path)
        return
    if os.path.isdir(path):
        for dirpath, dirnames, filenames in os.walk(path, topdown=False):
            for filename in filenames:
                os.remove(os.path.join(dirpath, filename))
            for dirname in dirnames:
                os.rmdir(os.path.join(dirpath, dirname))
        os.rmdir(path)


def resolve(version: str, expected: str | None) -> str:
    auth = token()
    _body, digest = fetch_manifest(version, auth, ACCEPT_INDEX)
    if expected and expected != digest:
        fail(f"graviteeio/am-management-api:{version} is {digest}, want {expected}")
    return digest


def extract(index_digest: str, destination: str) -> None:
    if not index_digest.startswith("sha256:"):
        fail(f"extract requires an index digest, got {index_digest}")
    os.makedirs(destination, exist_ok=True)
    auth = token()
    index, actual = load_manifest(index_digest, auth, ACCEPT_INDEX)
    if actual != index_digest:
        fail(f"index {index_digest} body hashes to {actual}")
    manifest = platform_manifest(index, auth, index_digest)
    layers = manifest.get("layers") or []
    if not layers:
        fail(f"manifest {index_digest} has no layers")
    for index_number, layer in enumerate(layers, start=1):
        digest = layer.get("digest")
        size = layer.get("size", 0)
        if not isinstance(digest, str):
            fail(f"layer {index_number} has no digest")
        print(
            f"extracting layer {index_number}/{len(layers)} ({size} bytes) {digest}",
            file=sys.stderr,
        )
        with tempfile.NamedTemporaryFile(prefix="am-layer-", suffix=".tar.gz") as blob:
            download_blob(auth, digest, blob)
            blob.flush()
            extract_layer(blob.name, destination)
    java = os.path.join(destination, "opt/java/openjdk/bin/java")
    libs = os.path.join(destination, "opt/graviteeio-am-management-api/lib")
    if not os.path.isfile(java) or not os.path.isdir(libs):
        fail("image does not contain the Management API runtime and libraries")


def main() -> None:
    if len(sys.argv) < 2:
        fail("usage: extract_image.py resolve <version> [sha256:...]\n"
             "       extract_image.py extract <sha256:...> <destination>")
    command = sys.argv[1]
    if command == "resolve":
        if len(sys.argv) not in (3, 4):
            fail("usage: extract_image.py resolve <version> [sha256:...]")
        expected = sys.argv[3] if len(sys.argv) == 4 else None
        print(resolve(sys.argv[2], expected))
        return
    if command == "extract":
        if len(sys.argv) != 4:
            fail("usage: extract_image.py extract <sha256:...> <destination>")
        extract(sys.argv[2], sys.argv[3])
        return
    fail(f"unknown command {command}")


if __name__ == "__main__":
    main()
