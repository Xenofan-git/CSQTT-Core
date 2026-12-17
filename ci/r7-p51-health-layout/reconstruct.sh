#!/usr/bin/env bash
set -euo pipefail
mkdir -p candidate dist
cat ci/r7-p1/source.tar.gz.part-* > candidate/source.tar.gz
echo '1979f1f9b062b519c13bce59cde4fa5a04dedbb1dd602df1376bcf1b3c9de9cd  candidate/source.tar.gz' | sha256sum -c -
tar -xzf candidate/source.tar.gz -C candidate
python3 ci/r7-p5/apply.py candidate/controller
cp ci/r7-p5/csqtt_health_linux*.go candidate/controller/
echo '6440dcf2d8ada39e3d8d86156a391a8ae4f33a3bcf49b8a26c5e5064c8f833f3  ci/r7-p51/claude-overlay.tar.gz' | sha256sum -c -
tar -xzf ci/r7-p51/claude-overlay.tar.gz -C candidate/controller
python3 ci/r7-p51/finish.py candidate/controller
python3 ci/r7-p51-dataplane/route_loss_fix.py candidate/controller
cp ci/r7-p51-dataplane/dataplane_linux_test.go ci/r7-p51/r7p51_linux_test.go candidate/controller/
cp candidate/controller/frontend/index.html dist/before.html
python3 ci/r7-p51-health-layout/apply.py candidate/controller
python3 - <<'PY'
import pathlib,re
s=pathlib.Path('candidate/controller/frontend/index.html').read_text()
pathlib.Path('dist/inline.js').write_text('\n'.join(re.findall(r'<script(?:\s[^>]*)?>(.*?)</script>',s,re.S)))
PY
node --check dist/inline.js
sha256sum candidate/controller/frontend/index.html
