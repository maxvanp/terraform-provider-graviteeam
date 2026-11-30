#!/usr/bin/env bash
#
# Refresh docs/openapi.yaml for a Gravitee AM Management API version.
#
# The old upstream URL returns 404, including for tags that used to exist:
#   https://raw.githubusercontent.com/gravitee-io/gravitee-access-management/<version>/docs/mapi/openapi.yaml
# gravitee-io/gravitee-access-management is no longer publicly readable, and the
# release archives are not a substitute.
#
# The reproducible source is the published image graviteeio/am-management-api:<version>.
# Gravitee generates docs/mapi/openapi.yaml at build time with swagger-maven-plugin-jakarta
# (profile generate-oas): it scans
# io.gravitee.am.management.handlers.management.api.resources with prettyPrint and
# sortOutput enabled. The image ships those classes, including GraviteeApiDefinition,
# which is the ReaderListener that sorts the document and sets info.version.
# scripts/openapi/generate-openapi.jar runs that same scan with the image's Java
# runtime and jars. Its sha256 is scripts/openapi/generate-openapi.jar.sha256
# (`make check-openapi-generator` fails if the jar drifts). The class cannot be
# recompiled without the image jars, so CI checks that hash instead of rebuilding.
# The Apache license header kept in docs/openapi.yaml is prepended afterwards.
# `./scripts/update-openapi.sh 4.13.8` rewrites the committed snapshot. That 4.13.8
# snapshot was generated from
# graviteeio/am-management-api@sha256:20fb96b697e9688f96f9a87cc7643e8f00ceb29a1f05d752eec4550e2b3ad73c.
#
# The tag is resolved to its multi-arch index digest. The manifest body must
# hash to the registry Docker-Content-Digest, and an optional pin refuses a
# moved tag: `./scripts/update-openapi.sh 4.13.8 sha256:...` or
# `./scripts/update-openapi.sh 4.13.8@sha256:...`. Docker then runs that digest.
# Without Docker, and only on Linux, scripts/openapi/extract_image.py downloads
# the same index and checks every layer blob. The image JRE is a Linux musl
# Temurin build: a glibc host needs /lib/ld-musl-*.so.1 (package "musl"), and
# macOS or Windows cannot run it. Those hosts need Docker.
#
# Rebuild scripts/openapi/generate-openapi.jar after changing GenerateOpenApi.java.
# Compile against the image jars with a JDK, then refresh the checksum:
#   javac --release 17 -proc:none \
#     -cp '<image>/opt/graviteeio-am-management-api/lib/*:<image>/opt/graviteeio-am-management-api/lib/ext/*' \
#     -d /tmp/oasgen scripts/openapi/GenerateOpenApi.java
#   cp scripts/openapi/logback.xml /tmp/oasgen/logback.xml
#   jar cfe scripts/openapi/generate-openapi.jar GenerateOpenApi -C /tmp/oasgen .
#   sha256sum scripts/openapi/generate-openapi.jar > scripts/openapi/generate-openapi.jar.sha256

set -euo pipefail

ref="${1:-4.13.8}"
pin="${2:-${OPENAPI_IMAGE_DIGEST:-}}"
if [[ "${ref}" == *@sha256:* ]]; then
  version="${ref%%@*}"
  pin="sha256:${ref#*@sha256:}"
else
  version="${ref}"
fi
repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
generator_dir="${repo_root}/scripts/openapi"
jar="${generator_dir}/generate-openapi.jar"
checksum="${generator_dir}/generate-openapi.jar.sha256"
dest="${repo_root}/docs/openapi.yaml"
image_repo="graviteeio/am-management-api"

if [[ ! -f "${jar}" || ! -f "${checksum}" ]]; then
  echo "missing OpenAPI generator jar or checksum: ${jar}" >&2
  exit 1
fi
(
  cd "${repo_root}"
  sha256sum -c scripts/openapi/generate-openapi.jar.sha256
)

work="$(mktemp -d)"
trap 'rm -rf "${work}"' EXIT
body="${work}/openapi.yaml"

use_docker=0
if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
  use_docker=1
elif [[ "$(uname -s)" != "Linux" ]]; then
  echo "Docker is required to refresh the OpenAPI snapshot on $(uname -s)." >&2
  echo "The ${image_repo} runtime is a Linux image, so the registry fallback cannot execute it here." >&2
  exit 1
fi

if [[ -n "${pin}" ]]; then
  image_digest="$(python3 "${generator_dir}/extract_image.py" resolve "${version}" "${pin}")"
else
  image_digest="$(python3 "${generator_dir}/extract_image.py" resolve "${version}")"
fi
image="${image_repo}@${image_digest}"
echo "Resolved ${image_repo}:${version} to ${image_digest}"

generate_with_docker() {
  mkdir -p "${work}/out"
  docker run --rm \
    --user "$(id -u):$(id -g)" \
    -v "${generator_dir}:/generator:ro" \
    -v "${work}/out:/out" \
    --entrypoint /bin/sh \
    "${image}" \
    -c "exec java -cp \"/generator/generate-openapi.jar:/opt/graviteeio-am-management-api/lib/*:/opt/graviteeio-am-management-api/lib/ext/*\" GenerateOpenApi /out/openapi.yaml"
  cp "${work}/out/openapi.yaml" "${body}"
}

generate_from_registry() {
  local image_root="${work}/image"
  python3 "${generator_dir}/extract_image.py" extract "${image_digest}" "${image_root}"
  local java="${image_root}/opt/java/openjdk/bin/java"
  if ! "${java}" -version >/dev/null 2>&1; then
    echo "The ${image} JRE did not start. It is a musl build." >&2
    echo "Install musl so /lib/ld-musl-*.so.1 exists, or run this script on a host with Docker." >&2
    exit 1
  fi
  local classpath="${jar}:${image_root}/opt/graviteeio-am-management-api/lib/*:${image_root}/opt/graviteeio-am-management-api/lib/ext/*"
  "${java}" -cp "${classpath}" GenerateOpenApi "${body}"
}

if [[ "${use_docker}" == 1 ]]; then
  echo "Generating docs/openapi.yaml from ${image} with Docker"
  generate_with_docker
else
  echo "Generating docs/openapi.yaml from ${image} via Docker Hub"
  generate_from_registry
fi

python3 - "${body}" "${dest}" "${version}" <<'PY'
import pathlib
import sys

body, dest, version = sys.argv[1:]
text = pathlib.Path(body).read_text()
if not text.startswith("openapi:"):
    sys.exit("generated OpenAPI document does not start with the openapi key")

lines = text.splitlines(keepends=True)
in_info = False
patched = False
for index, line in enumerate(lines):
    if line.startswith("info:"):
        in_info = True
        continue
    if not in_info:
        continue
    if line.startswith("  version:"):
        current = line.split(":", 1)[1].strip().strip("\"'")
        if current != version:
            lines[index] = f"  version: {version}\n"
            print(
                f"patched info.version from {current} to {version}",
                file=sys.stderr,
            )
        patched = True
        break
    if line and not line.startswith(" "):
        break
if not patched:
    sys.exit("generated OpenAPI document has no info.version")

header = """#
# Copyright (C) 2015 The Gravitee team (http://gravitee.io)
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#         http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#

"""
target = pathlib.Path(dest)
temporary = target.with_suffix(target.suffix + ".tmp")
temporary.write_text(header + "".join(lines))
temporary.replace(target)
print(f"Updated {dest} from {version}")
PY
