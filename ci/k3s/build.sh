#!/usr/bin/env bash
set -euo pipefail
umask 077

: "${SOURCE_SHA:?}" "${K3S_REGISTRY:?}" "${OCI_REGISTRY_CA:?}" "${OCI_REGISTRY_PASSWORD:?}" "${GITHUB_OUTPUT:?}" "${RUNNER_TEMP:?}"
[[ "$SOURCE_SHA" =~ ^[0-9a-f]{40}$ ]]
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
registry=$K3S_REGISTRY
temp=$(mktemp -d "$RUNNER_TEMP/portfolio-build.XXXXXXXX")
builder="portfolio-${GITHUB_RUN_ID}-${GITHUB_RUN_ATTEMPT}"
export DOCKER_CONFIG="$temp/docker"
mkdir -p "$DOCKER_CONFIG"

cleanup() {
    docker buildx rm "$builder" >/dev/null 2>&1 || true
    chmod -R u+w "$temp"
    find "$temp" -depth -delete
}
trap cleanup EXIT

printf '::add-mask::%s\n' "$registry"
printf '%s\n' "$OCI_REGISTRY_CA" > "$temp/ca.pem"
cat > "$temp/buildkitd.toml" <<CONFIG
[worker.oci]
  max-parallelism = 2
[registry."$registry"]
  ca = ["$temp/ca.pem"]
CONFIG

printf '%s' "$OCI_REGISTRY_PASSWORD" | python3 -c '
import base64, json, sys
credential = base64.b64encode(b"portfolio-ci:" + sys.stdin.buffer.read()).decode()
json.dump({"auths": {sys.argv[1]: {"auth": credential}}}, sys.stdout)
' "$registry" > "$DOCKER_CONFIG/config.json"
unset OCI_REGISTRY_PASSWORD

[[ "$(git -C "$root" rev-parse HEAD)" == "$SOURCE_SHA" ]]
mkdir "$temp/source"
git -C "$root" archive "$SOURCE_SHA" web rag requirements.txt | tar -x -C "$temp/source"
cp "$root/ci/k3s/nginx.conf" "$temp/source/web/nginx.k3s.conf"

docker buildx create --name "$builder" --driver docker-container \
    --driver-opt memory=4g --driver-opt cpu-quota=250000 \
    --buildkitd-config "$temp/buildkitd.toml" >/dev/null
build_image() {
    local component=$1 dockerfile=$2 context=$3 image="$registry/portfolio/$1" digest
    docker buildx build --builder "$builder" --platform linux/amd64 \
        --file "$dockerfile" --label "org.opencontainers.image.revision=$SOURCE_SHA" \
        --tag "$image:$SOURCE_SHA" --push --provenance=false --sbom=false \
        --metadata-file "$temp/metadata-$component.json" "$context"
    digest=$(jq -er '."containerimage.digest" | select(test("^sha256:[0-9a-f]{64}$"))' "$temp/metadata-$component.json")
    printf '%s_digest=%s\n' "$component" "$digest" >> "$GITHUB_OUTPUT"
}

mkdir -p "$temp/rag-context/rag/data"
cp "$temp/source/requirements.txt" "$root/ci/k3s/prepare-index.py" "$temp/rag-context/"
cp -R "$temp/source/rag/app" "$temp/source/rag/tests" "$temp/rag-context/rag/"
cp -R "$temp/source/rag/data/uploads" "$temp/rag-context/rag/data/"
build_image rag "$root/ci/k3s/RAG.Containerfile" "$temp/rag-context"
build_image web "$root/ci/k3s/Containerfile" "$temp/source/web"
