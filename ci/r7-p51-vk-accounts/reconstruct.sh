#!/usr/bin/env bash
set -euo pipefail
bash ci/r7-p51-vk-browsing/reconstruct.sh
(
 cd candidate
 sha256sum -c ../ci/r7-p51-vk-accounts/BASE-SHA256SUMS
 patch --batch --fuzz=0 -p1 < ../ci/r7-p51-vk-accounts/changes.patch
)
(
 cd candidate
 printf '%s  %s\n' 5790bb50317c61b294034638de8603fb111d254b30963ccf4f821cc4078dd6ed controller/frontend/index.html | sha256sum -c
 patch --batch --fuzz=0 -p1 < ../ci/r7-p51-vk-accounts/buttons.patch
)
