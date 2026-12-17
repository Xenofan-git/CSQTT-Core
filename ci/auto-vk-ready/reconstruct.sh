#!/usr/bin/env bash
set -euo pipefail
bash ci/r7-p51-vk-accounts/reconstruct.sh
(
 cd candidate
 sha256sum -c ../ci/auto-vk-ready/BASE-SHA256SUMS
 patch --batch --fuzz=0 -p1 < ../ci/auto-vk-ready/browser.patch
 patch --batch --fuzz=0 -p1 < ../ci/auto-vk-ready/oauth.patch
 cp -R ../ci/auto-vk-ready/overlay/. controller/
)
python3 ci/auto-vk-ready/ui.py candidate/controller/frontend/index.html

python3 ci/auto-vk-ready/test_navigation.py candidate/controller/vk-browser-runtime.py
