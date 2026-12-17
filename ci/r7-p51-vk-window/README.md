# Browser window, language and buttons
Apply the overlay to the exact accepted health-layout source via reconstruct.sh.
WebKit language preference is Russian, then English fallback; VK's own persisted
site language can take precedence. No changes to VK identity, credentials or OAuth.
The native Back control uses normal browser history, with entry-page fallback
only for the ordinary login (not OAuth). noVNC's 4:3 image is centered without
distortion and any remaining margins inherit the panel surface.
The five manual buttons use 3+2 centered; six tunnel actions use 3+3.

The independently generated Noto font archive contains Debian 13 package files
and their licenses, including CJK and Indic coverage, with SHA manifests and
package provenance. For installation, verify the artifact archive digest
against the accepted record, validate inner SHA256SUMS in a temporary directory,
and copy the fonts directory under the private browser rootfs
/usr/local/share/fonts/csqtt-noto, not the host. Refresh rootfs fontconfig cache
and verify representative language glyphs. Do not alter a running browser
session, profile, or global host language. A subsequent rootfs build must
incorporate the same fonts and license records; the current full rootfs tarball
is not rebuilt by this workflow.
