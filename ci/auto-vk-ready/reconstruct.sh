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

cp candidate/controller/frontend/index.html dist/auto-vk-ui-baseline.html
python3 ci/auto-vk-ready/ui_acceptance_fix.py candidate/controller
node ci/auto-vk-ready/test_acceptance_node.js dist/auto-vk-ui-baseline.html candidate/controller/frontend/index.html | tee dist/auto-vk-node-ui.log
rm dist/auto-vk-ui-baseline.html

python3 ci/auto-vk-ready/test_navigation.py candidate/controller/vk-browser-runtime.py
