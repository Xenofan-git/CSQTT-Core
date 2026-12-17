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
 printf '%s  %s\n' 1b86cb12bb894f23fda816d4f0500c47da611ae4a9e3ca066b77841f10166230 controller/vk_manual_api_linux_test.go | sha256sum -c
 patch --batch --fuzz=0 -p1 < ../ci/r7-p51-vk-accounts/buttons.patch
)

(cd candidate; patch --batch --fuzz=0 -p1 < ../ci/r7-p51-vk-accounts/token-tab.patch)
