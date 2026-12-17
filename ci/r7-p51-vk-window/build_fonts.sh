#!/bin/bash
# Run in official Debian 13 build container. apt verifies signed repository metadata.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y --no-install-recommends python3 python3-gi gir1.2-webkit2-4.1 xvfb xauth fontconfig fonts-noto-core fonts-noto-cjk >/dev/null
mkdir -p /tmp/csqtt-fonts /work/dist/fonts
cd /tmp/csqtt-fonts
apt-get download fonts-noto-core fonts-noto-cjk
sha256sum ./*.deb > /work/dist/fonts/DEB-SHA256SUMS
for p in ./*.deb; do dpkg-deb -f "$p" Package Version Architecture; dpkg-deb -x "$p" unpacked; done > /work/dist/fonts/PACKAGES
mkdir -p sidecar/fonts sidecar/licenses
# Isolated install target for browser rootfs only, no global host font changes.
find unpacked/usr/share/fonts -type f \( -name '*.ttf' -o -name '*.otf' -o -name '*.ttc' \) -exec cp -t sidecar/fonts {} +
for p in fonts-noto-core fonts-noto-cjk; do cp -L "unpacked/usr/share/doc/$p/copyright" "sidecar/licenses/$p.copyright"; done
(cd sidecar && find fonts licenses -type f -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
tar -C sidecar -czf /work/dist/fonts/csqtt-vk-noto-fonts.tar.gz fonts licenses SHA256SUMS
(cd /work/dist/fonts && sha256sum csqtt-vk-noto-fonts.tar.gz > ARCHIVE-SHA256SUMS)
python3 /work/ci/r7-p51-vk-window/install_fonts.py /work/dist/fonts/csqtt-vk-noto-fonts.tar.gz "$(cut -d' ' -f1 /work/dist/fonts/ARCHIVE-SHA256SUMS)"
for cp in 0416 05d0 0639 0905 0985 0b85 0e01 1780 1000 4e2d 3042 ac00 0f40; do
  test -n "$(fc-list ":charset=$cp" family)" || { echo "missing Unicode U+$cp"; exit 1; }
  printf 'U+%s font coverage PASS\n' "$cp"
done
# Real WebKitGTK fixture only; no external provider, no real accounts.
cd /work
WEBKIT_DISABLE_SANDBOX_THIS_IS_DANGEROUS=1 xvfb-run -a /usr/bin/python3 ci/r7-p51-vk-window/test_webkit.py candidate/controller/vk-browser-runtime.py
