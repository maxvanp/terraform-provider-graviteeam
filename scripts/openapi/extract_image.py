#!/usr/bin/env python3
"""Extract graviteeio/am-management-api:<version> from Docker Hub.

The Management API image is published as a multi-arch OCI index. This downloads
the linux layer for the current machine and unpacks it. No Docker daemon is
required. Blob digests are checked before extraction.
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
    if not value:
        fail("Docker Hub did not return a pull token")
    return value


def fetch_json(url: str, auth: str, accept: str) -> dict:
    request = urllib.request.Request(
        url,
        headers={"Authorization": f"Bearer {auth}", "Accept": accept},
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")[:300]
        fail(f"GET {url} returned HTTP {exc.code}: {body}")


def select_manifest(index: dict, auth: str, version: str) -> dict:
    if "layers" in index:
        return index
    manifests = index.get("manifests") or []
    arch = os.environ.get("OPENAPI_IMAGE_ARCH") or ARCH.get(os.uname().machine)
    if not arch:
        fail(f"unsupported machine architecture {os.uname().machine}")
    for item in manifests:
        platform = item.get("platform") or {}
        if platform.get("os") == "linux" and platform.get("architecture") == arch:
            digest = item.get("digest")
            if not digest:
                fail("platform manifest has no digest")
            return fetch_json(f"{REGISTRY}/v2/{REPO}/manifests/{digest}", auth, ACCEPT_MANIFEST)
    fail(f"graviteeio/am-management-api:{version} has no linux/{arch} image")


def download_blob(auth: str, digest: str, dest) -> None:
    algo, _, hexdigest = digest.partition(":")
    if algo != "sha256" or not hexdigest:
        fail(f"unsupported blob digest {digest}")
    request = urllib.request.Request(
        f"{REGISTRY}/v2/{REPO}/blobs/{digest}",
        headers={"Authorization": f"Bearer {auth}"},
    )
    digest_hash = hashlib.sha256()
    with urllib.request.urlopen(request, timeout=300) as response:
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            digest_hash.update(chunk)
            dest.write(chunk)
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


def main() -> None:
    if len(sys.argv) != 3:
        fail("usage: extract_image.py <version> <destination>")
    version, destination = sys.argv[1], sys.argv[2]
    os.makedirs(destination, exist_ok=True)
    auth = token()
    index = fetch_json(f"{REGISTRY}/v2/{REPO}/manifests/{version}", auth, ACCEPT_INDEX)
    manifest = select_manifest(index, auth, version)
    layers = manifest.get("layers") or []
    if not layers:
        fail(f"graviteeio/am-management-api:{version} manifest has no layers")
    for index_number, layer in enumerate(layers, start=1):
        digest = layer.get("digest")
        size = layer.get("size", 0)
        print(
            f"extracting layer {index_number}/{len(layers)} ({size} bytes)",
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


if __name__ == "__main__":
    main()
