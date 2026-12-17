#!/usr/bin/env bash
set -euo pipefail
bash ci/r7-p51-health-layout/reconstruct.sh
cp candidate/controller/frontend/index.html dist/before-vk.html
python3 ci/r7-p51-vk-window/apply.py candidate/controller
python3 -m py_compile candidate/controller/vk-browser-runtime.py
python3 - <<'PY'
import pathlib,re
s=pathlib.Path('candidate/controller/frontend/index.html').read_text()
pathlib.Path('dist/vk-inline.js').write_text('\n'.join(re.findall(r'<script(?:\s[^>]*)?>(.*?)</script>',s,re.S)))
PY
node --check dist/vk-inline.js
sha256sum candidate/controller/frontend/index.html candidate/controller/vk-browser-runtime.py
