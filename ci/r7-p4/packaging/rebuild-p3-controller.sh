#!/usr/bin/env bash
# Rebuild the byte-identical P3 controller retained by the R7-P4 bundle.
set -euo pipefail
export LC_ALL=C TZ=UTC CGO_ENABLED=0 GOOS=linux GOARCH=arm64 GOTOOLCHAIN=local
P3=a6f08ee5f02bff31551cdd71276a403de4f270d7
CONTROLLER=3a2ae15f44733cfc3e150a024ddd1a547f4c26128cd1f833f85828fe4e9c87cb
input="$(realpath -e -- "${1:?local Git clone containing the pinned P3 commit}")"
out="$(realpath -m -- "${2:?new output file}")"
test ! -e "$out" && test ! -L "$out"
test "$(uname -m)" = aarch64
test "$(go version)" = 'go version go1.26.0 linux/arm64'
tmp="$(mktemp -d)"; trap 'rm -rf -- "$tmp"' EXIT
git -C "$tmp" init -q
git -C "$tmp" fetch --no-tags --depth=1 "$input" "$P3"
git -C "$tmp" checkout -q --detach FETCH_HEAD
cd "$tmp"
test "$(git rev-parse HEAD)" = "$P3"
mkdir -p candidate dist
cat ci/r7-p1/source.tar.gz.part-* > candidate/source.tar.gz
echo '1979f1f9b062b519c13bce59cde4fa5a04dedbb1dd602df1376bcf1b3c9de9cd  candidate/source.tar.gz' | sha256sum --strict -c -
tar -xzf candidate/source.tar.gz -C candidate
cd candidate/controller
go build -trimpath -ldflags="-s -w -X main.buildCommit=$P3 -X main.buildRunID=49265592850 -X main.buildRunNumber=4 -X main.buildDate=2026-12-14T10:30:31Z -X main.buildBranch=ci/r7-p1-20261214" -o ../../dist/csqtt-core-headless-linux-arm64 .
cd ../../dist
echo "$CONTROLLER  csqtt-core-headless-linux-arm64" | sha256sum --strict -c -
install -m 0755 csqtt-core-headless-linux-arm64 "$out"
