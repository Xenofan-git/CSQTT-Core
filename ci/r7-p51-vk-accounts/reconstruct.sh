#!/usr/bin/env bash
set -euo pipefail
bash ci/r7-p51-vk-browsing/reconstruct.sh
(
 cd candidate
 sha256sum -c ../ci/r7-p51-vk-accounts/BASE-SHA256SUMS
 patch --batch --fuzz=0 -p1 < ../ci/r7-p51-vk-accounts/changes.patch
)
