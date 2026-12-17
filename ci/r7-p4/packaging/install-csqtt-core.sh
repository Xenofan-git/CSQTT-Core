#!/usr/bin/env bash
# CSQTT Core — offline one-command installer / updater for the panel HOST (Debian 13 / Ubuntu 24.04+ ARM64).  R7-P4
# Offline WebKit runtime SHA-256: 664dafc082eaa50e6ca4f6cd554368529bca301e65385425ab5189e18437fc59
# Installs the existing controller (embedded panel), the original CSQTTR 2.5.3 client, the pinned sing-box 1.14.4
# and the three Core10 server packages used by Deploy, in the layout of the existing NanoPi installation.
# Not the server Deploy script (deploy-csqtt-core-253.sh runs on a VPS through the panel's Deploy).
#
# TRUST: SHA256SUMS inside the bundle is NOT an authenticity root (it can be edited together with the bundle).
# Before running ANYTHING from the bundle, verify the SHA-256 of SHA256SUMS against the value from the owner's
# accepted record (later: the published release checksum/signature), then pass it as --bundle-sha256.
# The component set, their bundle paths, target paths, sizes and SHA-256 are fixed in this script (below);
# components.txt is informational only.
#
# Usage (root, from the unpacked bundle):
#   ./install-csqtt-core.sh --bundle-sha256 HEX [--webkit-archive TAR.GZ] [--sing-box FILE | --sing-box-archive TAR.GZ]   install / update
#   ./install-csqtt-core.sh --bundle-sha256 HEX --check [...]     read-only preflight: writes nothing anywhere
#   ./install-csqtt-core.sh --rollback [BACKUP_ID] [--with-data]   restore the exact previous component set
#   ./install-csqtt-core.sh --uninstall [--purge]                  service+components moved to a backup, data kept
#   ./install-csqtt-core.sh --list-backups
# Exit codes: 0 ok, 1 refused/failed before changes, 2 usage, 3 failed and ROLLED BACK, 4 ROLLBACK_FAILED.
set -Eeuo pipefail
umask 022
export LC_ALL=C

readonly PREFIX=/usr/local/libexec/csqtt-core BIN=/usr/local/libexec/csqtt-core/bin
readonly ETC=/etc/csqtt-core ENVF=/etc/csqtt-core/panel.env DATA=/var/lib/csqtt-core
readonly PKGDIR=/var/lib/csqtt-core/.config/csqtt-core/server-packages
readonly UNIT=csqtt-core.service UNITF=/etc/systemd/system/csqtt-core.service
readonly STATE=/var/lib/csqtt-core-installer LOCK=/run/csqtt-core-installer.lock
readonly CRED_NOTE=/root/csqtt-core-panel-credentials.txt
readonly UNIT_DESC="CSQTT Core Linux ARM64 native headless panel and Sing-box"
readonly EXPECT_LABEL="csqtt-client/2.5.3-candidate"
readonly SINGBOX_SHA=d953af885f11d6b547c21a3c0ffe70796963afc802fab959d548311002b4908a SINGBOX_SIZE=75956453
# Fixed release component set: name | bundle path | size | sha256 | target
readonly RELEASE=(
  "controller|bin/csqtt-core-go-supervisor-arm64|14221474|3a2ae15f44733cfc3e150a024ddd1a547f4c26128cd1f833f85828fe4e9c87cb|$BIN/csqtt-core-headless"
  "client|bin/csqtt-core-original-client-250-arm64|12147096|4880177f7e8f37675294f6f592a957d4cd89da72f6ec1c1371f54eaad0fac458|$BIN/csqtt-client-250"
  "server-amd64|server-packages/csqtt-core8-linux-amd64|11834968|dcf8583a1ca9dad442f47828c2553c9a21d1a12e5d5c3b176f5a5d06ceb9fa80|$PKGDIR/csqtt-core8-linux-amd64"
  "server-arm64|server-packages/csqtt-core8-linux-arm64|10119160|2a6bee911c7c4585881bf042dc12aa3da8f6c5c39c677bb568b79c9a808c40c8|$PKGDIR/csqtt-core8-linux-arm64"
  "server-armv7|server-packages/csqtt-core8-linux-armv7|9350760|3a0d5744d1704d303f2bd3b163dc838fc392e0ddcb210d9d4e783ca47d4995f5|$PKGDIR/csqtt-core8-linux-armv7"
)
# Every file the installer manages (snapshot/restore set). Nothing else is ever replaced or removed.
readonly MANAGED=("controller|$BIN/csqtt-core-headless" "client|$BIN/csqtt-client-250" "sing-box|$BIN/sing-box" "unit|$UNITF"
  "server-amd64|$PKGDIR/csqtt-core8-linux-amd64" "server-arm64|$PKGDIR/csqtt-core8-linux-arm64" "server-armv7|$PKGDIR/csqtt-core8-linux-armv7")
HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"

WEBKIT_ARCHIVE=""
MODE=install SINGBOX_FILE="" SINGBOX_ARCHIVE="" BACKUP_ID="" WITH_DATA=0 PURGE=0 BUNDLE_SHA=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --bundle-sha256) BUNDLE_SHA="${2:?}"; shift 2 ;;
    --webkit-archive) WEBKIT_ARCHIVE="${2:?}"; shift 2 ;;
    --sing-box) SINGBOX_FILE="${2:?}"; shift 2 ;;
    --sing-box-archive) SINGBOX_ARCHIVE="${2:?}"; shift 2 ;;
    --check) MODE=check; shift ;;
    --verify-bundle-only) MODE=verify-bundle-only; shift ;;
    --rollback) MODE=rollback; shift; if [[ $# -gt 0 && "$1" != --* ]]; then BACKUP_ID="$1"; shift; fi ;;
    --with-data) WITH_DATA=1; shift ;;
    --uninstall) MODE=uninstall; shift ;;
    --purge) PURGE=1; shift ;;
    --list-backups) MODE=list; shift ;;
    -h|--help) sed -n '2,22p' "$0"; exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done

WRITES=0   # 0 until a mutating mode has initialised STATE; --check never sets it
log() { local m; m="$(date -u +%FT%TZ) $*"; echo "$m" >&2; if ((WRITES)); then echo "$m" >> "$STATE/install.log"; fi; }
die() { log "ERROR: $*"; exit 1; }
sha() { sha256sum < "$1" | cut -c1-64; }
size() { stat -c %s "$1"; }
mkd() { [[ -d "$2" ]] || install -d -m "$1" "$2"; }   # never changes the mode of an existing directory
init_state() {
  local p
  for p in "$STATE" "$STATE/backups"; do
    [[ ! -L "$p" ]] || die "unsafe snapshot directory"
    mkd 0700 "$p"
    [[ -d "$p" && "$(stat -c '%u:%a' "$p")" == 0:700 ]] || die "snapshot directory must be root-only"
  done
  WRITES=1; exec 9>"$LOCK"; flock -n 9 || die "another installer run is active"
}
status() { echo "$1" > "$STATE/last-status"; }

# ---------- read-only preflight ----------
preflight() {
  [[ $EUID -eq 0 ]] || { echo "run as root" >&2; exit 1; }
  [[ "$(uname -s)" == Linux ]] || { echo "Linux required" >&2; exit 1; }
  case "$(uname -m)" in aarch64|arm64) ;; *) echo "unsupported architecture $(uname -m): this bundle is ARM64 only" >&2; exit 1 ;; esac
  [[ "$(cat /proc/1/comm 2>/dev/null)" == systemd ]] || { echo "systemd (PID 1) required" >&2; exit 1; }
  local c missing=()
  for c in systemctl sha256sum stat install mv cp tar gzip curl ss ip flock getconf od sed awk python3; do command -v "$c" >/dev/null || missing+=("$c"); done
  ((${#missing[@]} == 0)) || { echo "missing required commands: ${missing[*]} (Debian/Ubuntu: apt install curl iproute2 util-linux tar gzip coreutils)" >&2; exit 1; }
  local g; g="$(getconf GNU_LIBC_VERSION 2>/dev/null | awk '{print $2}')"
  [[ "$g" =~ ^([0-9]+)\.([0-9]+) ]] || { echo "cannot determine glibc version" >&2; exit 1; }
  if (( BASH_REMATCH[1] < 2 || (BASH_REMATCH[1] == 2 && BASH_REMATCH[2] < 38) )); then
    echo "glibc $g found; the CSQTTR 2.5.3 client needs glibc >= 2.38 (Debian 13 / Ubuntu 24.04 or newer)" >&2; exit 1; fi
  local lib found=0
  for lib in /lib/aarch64-linux-gnu/libgcc_s.so.1 /usr/lib/aarch64-linux-gnu/libgcc_s.so.1 /lib64/libgcc_s.so.1 /usr/lib64/libgcc_s.so.1; do [[ -e $lib ]] && found=1; done
  ((found)) || { echo "libgcc_s.so.1 missing (Debian/Ubuntu: apt install libgcc-s1)" >&2; exit 1; }
  [[ -e /lib/ld-linux-aarch64.so.1 ]] || { echo "ARM64 glibc loader /lib/ld-linux-aarch64.so.1 missing" >&2; exit 1; }
  if [[ -r /etc/os-release ]]; then local ID="" VERSION_ID="" PRETTY_NAME=""; . /etc/os-release
    case "${ID:-}:${VERSION_ID:-}" in debian:1[3-9]*|ubuntu:2[4-9].*|ubuntu:[3-9]*) ;; *) echo "note: ${PRETTY_NAME:-unknown OS} is not a tested target (Debian 13 / Ubuntu 24.04+); glibc check passed" >&2 ;; esac
  fi
  local p; for p in "$PREFIX" "$BIN" "$ETC" "$ENVF" "$DATA" "$UNITF" "$STATE" "$PKGDIR"; do [[ ! -L "$p" ]] || { echo "refusing symlinked path $p" >&2; exit 1; }; done
}

existing_install() {   # 0 = existing CSQTT Core install of this layout, 1 = clean; refuses foreign/unknown
  if [[ -e "$UNITF" ]]; then
    grep -Fqx "Description=$UNIT_DESC" "$UNITF" && grep -Fqx "ExecStart=$BIN/csqtt-core-headless" "$UNITF" \
      || die "$UNITF exists but is not the CSQTT Core panel unit; refusing to adopt it"
    return 0
  fi
  [[ ! -e "$BIN/csqtt-core-headless" ]] || die "$BIN/csqtt-core-headless exists without $UNITF; refusing to adopt an unknown installation"
  return 1
}

# ---------- bundle verification (trusted digest + fixed component set) ----------
verify_bundle() {
  [[ "$BUNDLE_SHA" =~ ^[0-9a-f]{64}$ ]] || die "--bundle-sha256 HEX is required: the SHA-256 of SHA256SUMS from the owner's accepted record (SHA256SUMS itself is not an authenticity root)"
  [[ -f "$HERE/SHA256SUMS" && ! -L "$HERE/SHA256SUMS" ]] || die "SHA256SUMS missing"
  [[ "$(sha "$HERE/SHA256SUMS")" == "$BUNDLE_SHA" ]] || die "SHA256SUMS does not match the trusted bundle digest $BUNDLE_SHA"
  awk '{print $2}' "$HERE/SHA256SUMS" | sort | uniq -d | grep -q . && die "duplicate paths in SHA256SUMS"
  awk '{print $2}' "$HERE/SHA256SUMS" | grep -Eq '(^/|(^|/)\.\.(/|$))' && die "unsafe path in SHA256SUMS"
  (cd "$HERE" && sha256sum -c --quiet --strict SHA256SUMS) >/dev/null 2>&1 || die "bundle content does not match SHA256SUMS"
  grep -Eq "^[0-9a-f]{64}  install-csqtt-core.sh$" "$HERE/SHA256SUMS" && [[ "$(sha "$0")" == "$(awk '$2=="install-csqtt-core.sh"{print $1}' "$HERE/SHA256SUMS")" ]] \
    || die "this installer is not the one covered by the trusted SHA256SUMS"
  [[ -f "$HERE/webkit-lifecycle.py" && ! -L "$HERE/webkit-lifecycle.py" ]] &&
    grep -Eq '^[0-9a-f]{64}  webkit-lifecycle[.]py$' "$HERE/SHA256SUMS" ||
    die "WebKit lifecycle helper not covered by the trusted manifest"
  local e name rel sz h tgt
  for e in "${RELEASE[@]}"; do IFS='|' read -r name rel sz h tgt <<< "$e"
    [[ -f "$HERE/$rel" && ! -L "$HERE/$rel" ]] || die "component $name missing or not a regular file: $rel"
    [[ "$(size "$HERE/$rel")" == "$sz" && "$(sha "$HERE/$rel")" == "$h" ]] || die "component $name differs from the release pin"
  done
  log "bundle verified: trusted digest $BUNDLE_SHA, ${#RELEASE[@]} fixed components (size + SHA-256 pinned in the installer)"
}

# sing-box: pinned binary from a file, from a release archive (streamed, never unpacked to disk unverified), or kept
SB_KIND=keep SB_MEMBER=""
resolve_singbox() {
  if [[ -n "$SINGBOX_ARCHIVE" ]]; then
    [[ -f "$SINGBOX_ARCHIVE" && ! -L "$SINGBOX_ARCHIVE" ]] || die "sing-box archive not found: $SINGBOX_ARCHIVE"
    local list n names
    list="$(tar -tvzf "$SINGBOX_ARCHIVE" 2>&1)" || die "sing-box archive is not a readable tar.gz"
    ! grep -q '^tar: ' <<< "$list" || die "sing-box archive listing produced warnings (e.g. absolute or rewritten member names): refused"
    names="$(tar -tzf "$SINGBOX_ARCHIVE" 2>&1)" || die "sing-box archive is not a readable tar.gz"
    ! grep -Eq '^/|(^|/)\.\.(/|$)|[[:space:]]|^tar: ' <<< "$names" || die "sing-box archive has absolute, parent-directory or whitespace member names: refused"
    n="$(grep -Ec '(^|/)sing-box$' <<< "$names" || true)"
    [[ "$n" == 1 ]] || die "sing-box archive must contain exactly one */sing-box member (found $n)"
    local line; line="$(awk '{f=$NF} f ~ /(^|\/)sing-box$/' <<< "$list")"
    [[ "${line:0:1}" == "-" ]] || die "sing-box member is not a regular file (links/devices refused)"
    SB_MEMBER="$(awk '{print $NF}' <<< "$line")"
    [[ ! "$SB_MEMBER" =~ (^/|(^|/)\.\.(/|$)) ]] || die "unsafe sing-box member path: $SB_MEMBER"
    [[ "$(awk '{print $3}' <<< "$line")" == "$SINGBOX_SIZE" ]] || die "sing-box member size is not $SINGBOX_SIZE"
    [[ "$(tar -xzOf "$SINGBOX_ARCHIVE" -- "$SB_MEMBER" | sha256sum | cut -c1-64)" == "$SINGBOX_SHA" ]] \
      || die "sing-box in the archive is not the pinned 1.14.4 binary (SHA-256 $SINGBOX_SHA)"
    SB_KIND=archive; log "sing-box: pinned 1.14.4 verified inside the archive (streamed, not unpacked)"
  elif [[ -n "$SINGBOX_FILE" ]]; then
    [[ -f "$SINGBOX_FILE" && ! -L "$SINGBOX_FILE" ]] || die "sing-box file not found: $SINGBOX_FILE"
    [[ "$(size "$SINGBOX_FILE")" == "$SINGBOX_SIZE" && "$(sha "$SINGBOX_FILE")" == "$SINGBOX_SHA" ]] \
      || die "sing-box is not the pinned 1.14.4 linux-arm64 binary (expected size $SINGBOX_SIZE, SHA-256 $SINGBOX_SHA)"
    SB_KIND=file; log "sing-box: pinned 1.14.4 verified from the supplied file"
  elif [[ -f "$BIN/sing-box" && "$(sha "$BIN/sing-box")" == "$SINGBOX_SHA" ]]; then
    SB_KIND=keep; log "sing-box: installed binary is the pinned 1.14.4, kept"
  else
    die "sing-box 1.14.4 (SHA-256 $SINGBOX_SHA) is required: pass --sing-box FILE or --sing-box-archive TAR.GZ (see README-INSTALL.md)"
  fi
}

# ---------- credentials / health ----------
cred() {
  local u p
  p="$(sed -n 's/^LALUNE_PANEL_PASSWORD=//p' "$ENVF" | tail -1)"; [[ -n "$p" ]] || p="$(sed -n 's/^CSQTT_WEB_PASS=//p' "$ENVF" | tail -1)"
  u="$(sed -n 's/^LALUNE_PANEL_USER=//p' "$ENVF" | tail -1)"; [[ -n "$u" ]] || u="$(sed -n 's/^CSQTT_WEB_USER=//p' "$ENVF" | tail -1)"
  printf '%s:%s' "${u:-admin}" "$p"
}
version_label() {
  local c; c="$(cred)"; c="${c//\\/\\\\}"; c="${c//\"/\\\"}"
  printf 'user = "%s"\n' "$c" | curl -fsS --max-time 4 -K - http://127.0.0.1:1062/version 2>/dev/null | sed -n 's/.*"core":"\([^"]*\)".*/\1/p' || true
}
health() { # $1 = expected core label or "" (any); $2 = require own LAN HTTPS if 1
  local i pid1 r1 label
  for i in $(seq 1 40); do
    sleep 1
    systemctl is-active -q "$UNIT" || continue
    [[ "$(curl -s -o /dev/null --max-time 3 -w '%{http_code}' http://127.0.0.1:1061/login || true)" == 200 ]] || continue
    if [[ "${2:-0}" == 1 ]]; then
      local pem="$DATA/.config/csqtt-core/lan-https.pem"
      [[ -f "$pem" && ! -L "$pem" ]] || continue
      [[ "$(curl -s -o /dev/null --max-time 3 --cacert "$pem" -w '%{http_code}' https://127.0.0.1:1063/login || true)" == 200 ]] || continue
    fi
    label="$(version_label)"; [[ -n "$label" ]] || continue
    [[ -z "$1" || "$label" == "$1" ]] || { log "health: core label '$label' != '$1'"; return 1; }
    pid1="$(systemctl show -p MainPID --value "$UNIT")"; r1="$(systemctl show -p NRestarts --value "$UNIT")"; sleep 5
    if [[ "$(systemctl show -p MainPID --value "$UNIT")" == "$pid1" && "$(systemctl show -p NRestarts --value "$UNIT")" == "$r1" ]] && systemctl is-active -q "$UNIT"; then
      log "health OK: active, MainPID $pid1 stable, login 200, core '$label'"; return 0; fi
    log "health: controller restarted during the stability window"; return 1
  done
  log "health: not healthy within 45 s"; return 1
}

write_unit() { # identical to the existing NanoPi unit
  cat > "$UNITF.csqtt-new" <<UNITEOF
[Unit]
Description=$UNIT_DESC
After=network-online.target
Wants=network-online.target
StartLimitIntervalSec=60
StartLimitBurst=5

[Service]
Type=simple
User=root
Group=root
WorkingDirectory=$DATA
Environment=HOME=$DATA
Environment=CSQTT_CORE_250_EXPERIMENT=isolated-only
Environment=CSQTT_250_ORIGINAL_CLIENT_BINARY=$BIN/csqtt-client-250
Environment=CSQTT_SING_BOX_BINARY=$BIN/sing-box
Environment=CSQTT_SING_BOX_DATA_DIR=$DATA/sing-box
Environment=CSQTT_SING_BOX_AUTOSTART=1
EnvironmentFile=$ENVF
ExecStart=$BIN/csqtt-core-headless
Restart=on-failure
RestartSec=3
KillMode=control-group
TimeoutStopSec=15
UMask=0077
NoNewPrivileges=true
LimitNOFILE=65535

[Install]
WantedBy=multi-user.target
UNITEOF
  chmod 0644 "$UNITF.csqtt-new"
}

# ---------- component snapshot (exact paths, presence, size, SHA-256, copies) ----------
B=""
VK_HELPER=""
PANEL_PAUSED=0
# A stopped controller cannot launch new sessions. Refuse when an orphan or
# transient profile-maintenance unit is still using either StateDirectory.
profile_quiesce() {
  local listed unit state name
  listed="$(systemctl list-units --type=service --state=active,activating,deactivating --all --no-legend --plain --no-pager)" || return 1
  while read -r unit _; do
    case "$unit" in
      csqtt-vk-*.service|run-*.service)
        name="$(systemctl show -p StateDirectory --value "$unit")" || return 1
        state="$(systemctl show -p ActiveState --value "$unit")" || return 1
        if [[ "$state" != inactive && "$state" != failed && "$name" =~ (^|[[:space:]])csqtt-core-vk-(auto|manual)(-2)?($|[[:space:]]) ]]; then
          log "WebKit is still using a profile. Close the authorization window and retry."
          return 1
        fi ;;
    esac
  done <<< "$listed"
}
pause_for_data() {
  local active
  active="$(systemctl show -p ActiveState --value "$UNIT")" || die "cannot read panel unit state"
  if [[ "$active" != inactive && "$active" != failed ]]; then
    PANEL_PAUSED=1
    stop_own || die "cannot stop the panel safely"
  fi
  profile_quiesce || die "browser profiles not quiescent; no data was moved"
}
resume_paused() {
  local rc=$?
  if ((rc && PANEL_PAUSED && ! SWAPPED)); then
    systemctl start "$UNIT" >/dev/null 2>&1 || log "previous panel could not be restarted"
  fi
}
profile_helper() {
  [[ -f "$VK_HELPER" && ! -L "$VK_HELPER" && "$(stat -c '%u:%a' "$VK_HELPER")" =~ ^0:(600|644|700|755)$ ]] \
    || die "protected WebKit lifecycle helper not available"
  python3 "$VK_HELPER" "$@"
}
new_backup() { # $1 = with data archive (1/0)
  local id; id="$(date -u +%Y%m%dT%H%M%SZ)-$$"; B="$STATE/backups/$id"
  install -d -m 0700 "$B/files"
  local e name tgt
  : > "$B/components.snapshot"
  for e in "${MANAGED[@]}"; do IFS='|' read -r name tgt <<< "$e"
    if [[ -f "$tgt" && ! -L "$tgt" ]]; then
      cp -p "$tgt" "$B/files/$name"
      printf 'present %s %s %s %s\n' "$name" "$(size "$tgt")" "$(sha "$tgt")" "$tgt" >> "$B/components.snapshot"
    elif [[ -e "$tgt" || -L "$tgt" ]]; then die "managed path $tgt is not a regular file; refusing"
    else printf 'absent %s - - %s\n' "$name" "$tgt" >> "$B/components.snapshot"; fi
  done
  # the copies must equal the recorded hashes (catches a component changing while it is copied)
  local st n sz h t; while read -r st n sz h t; do [[ $st == absent ]] || [[ "$(sha "$B/files/$n")" == "$h" ]] || die "snapshot copy of $n is inconsistent"; done < "$B/components.snapshot"
  if [[ "$1" == 1 ]] && [[ -d "$DATA" || -d "$ETC" ]]; then
    local need=$(( $(du -sk --exclude='upgrade-*' "$DATA" "$ETC" 2>/dev/null | awk '{s+=$1} END{print s+0}') + 51200 ))
    (( $(df -Pk "$STATE" | awk 'NR==2{print $4}') > need )) || die "not enough free space for the data backup (${need} KiB)"
    (umask 077; tar -C / --exclude='var/lib/csqtt-core/upgrade-*' -czf "$B/data.tgz" $( [[ -d $ETC ]] && echo etc/csqtt-core ) $( [[ -d $DATA ]] && echo var/lib/csqtt-core ))
  fi
  if [[ "$1" == 1 ]]; then
    profile_quiesce || die "browser profile session did not finish"
    profile_helper backup "$B/browser-profiles.tgz"
  fi
  echo "snapshot-format 2" > "$B/FORMAT"
  (cd "$B" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 -r sha256sum > SHA256SUMS)
  echo "$id" > "$STATE/last-backup"; BACKUP_ID="$id"
  log "snapshot $id: $(awk '{printf "%s=%s ", $2, $1}' "$B/components.snapshot")($(du -sh "$B" | cut -f1))"
}

# Strict snapshot validation. Never changes anything. On success SNAP_ST[name] / SNAP_H[name] hold the verified
# state of each of the seven MANAGED components; restore uses only those values and the fixed MANAGED targets.
readonly ID_RE='^[0-9]{8}T[0-9]{6}Z-[0-9]+$'
SNAP_ERR=""; declare -A SNAP_ST=() SNAP_H=()
is_managed() { local e; for e in "${MANAGED[@]}"; do [[ "${e%%|*}" == "$1" ]] && return 0; done; return 1; }
snap_check() { # $1 backup id, $2 with-data (1/0); returns 1 with SNAP_ERR set
  local id=$1 wd=$2 b p n f line e name tgt st sz h t i
  local -A listed=() exists=()
  SNAP_ST=(); SNAP_H=(); SNAP_ERR=""
  [[ "$id" =~ $ID_RE ]] || { SNAP_ERR="invalid backup id '$id'"; return 1; }
  b="$STATE/backups/$id"
  [[ -d "$b" && ! -L "$b" ]] || { SNAP_ERR="backup not found: $id"; return 1; }
  if [[ ! -e "$b/FORMAT" && ! -e "$b/components.snapshot" ]]; then
    SNAP_ERR="backup $id is a legacy/incomplete backup without a component snapshot (no server-package evidence); not restorable as a complete set"; return 1; fi
  [[ -d "$b/files" && ! -L "$b/files" ]] || { SNAP_ERR="backup $id: files/ missing or not a plain directory"; return 1; }
  for p in "$b"/* "$b"/.[!.]* "$b"/..?*; do [[ -e "$p" || -L "$p" ]] || continue; n=${p##*/}
    case "$n" in
      FORMAT|components.snapshot|SHA256SUMS|data.tgz|browser-profiles.tgz) [[ -f "$p" && ! -L "$p" ]] || { SNAP_ERR="backup $id: $n is not a regular file"; return 1; }; exists[$n]=1 ;;
      files) ;;
      moved-aside|replaced-data|removed) [[ -d "$p" && ! -L "$p" ]] || { SNAP_ERR="backup $id: $n is not a plain directory"; return 1; } ;;  # written after the snapshot, never read
      *) SNAP_ERR="backup $id: unexpected entry $n"; return 1 ;;
    esac
  done
  for p in "$b/files"/* "$b/files"/.[!.]* "$b/files"/..?*; do [[ -e "$p" || -L "$p" ]] || continue; n=${p##*/}
    [[ -f "$p" && ! -L "$p" ]] || { SNAP_ERR="backup $id: files/$n is not a regular file"; return 1; }
    is_managed "$n" || { SNAP_ERR="backup $id: unexpected copy files/$n"; return 1; }
    exists[files/$n]=1
  done
  printf 'snapshot-format 2\n' | cmp -s - "$b/FORMAT" || { SNAP_ERR="backup $id: FORMAT is not 'snapshot-format 2'"; return 1; }
  [[ -n "${exists[components.snapshot]:-}" && -n "${exists[SHA256SUMS]:-}" ]] || { SNAP_ERR="backup $id: components.snapshot or SHA256SUMS missing"; return 1; }
  # checksum manifest: only the known relative paths, each once, and exactly the files that exist
  while IFS= read -r line || [[ -n "$line" ]]; do
    [[ "$line" =~ ^[0-9a-f]{64}\ \ \./(FORMAT|components\.snapshot|data\.tgz|browser-profiles\.tgz|files/([a-z0-9-]+))$ ]] || { SNAP_ERR="backup $id: unexpected line in SHA256SUMS"; return 1; }
    f=${BASH_REMATCH[1]}
    [[ -z "${BASH_REMATCH[2]}" ]] || is_managed "${BASH_REMATCH[2]}" || { SNAP_ERR="backup $id: SHA256SUMS lists unknown copy $f"; return 1; }
    [[ -z "${listed[$f]:-}" ]] || { SNAP_ERR="backup $id: duplicate path $f in SHA256SUMS"; return 1; }
    [[ -n "${exists[$f]:-}" ]] || { SNAP_ERR="backup $id: SHA256SUMS lists missing file $f"; return 1; }
    listed[$f]=1
  done < "$b/SHA256SUMS"
  for f in "${!exists[@]}"; do [[ $f == SHA256SUMS || -n "${listed[$f]:-}" ]] || { SNAP_ERR="backup $id: $f is not covered by SHA256SUMS"; return 1; }; done
  (cd "$b" && sha256sum -c --quiet --strict SHA256SUMS) >/dev/null 2>&1 || { SNAP_ERR="backup $id is damaged (SHA256SUMS)"; return 1; }
  # component snapshot: exactly the seven MANAGED records, in order, nothing else
  local recs=(); mapfile -t recs < "$b/components.snapshot"
  [[ ${#recs[@]} == "${#MANAGED[@]}" && "$(wc -l < "$b/components.snapshot")" == "${#MANAGED[@]}" ]] \
    || { SNAP_ERR="backup $id: components.snapshot must hold exactly ${#MANAGED[@]} records"; return 1; }
  for i in "${!MANAGED[@]}"; do IFS='|' read -r name tgt <<< "${MANAGED[$i]}"; line=${recs[$i]}
    IFS=' ' read -r st n sz h t <<< "$line"
    [[ "$line" == "$st $n $sz $h $t" && "$n" == "$name" && "$t" == "$tgt" ]] || { SNAP_ERR="backup $id: record $((i+1)) is not the expected '$name' entry for $tgt"; return 1; }
    case "$st" in
      present)
        [[ "$sz" =~ ^(0|[1-9][0-9]{0,11})$ && "$h" =~ ^[0-9a-f]{64}$ ]] || { SNAP_ERR="backup $id: malformed size/SHA for $name"; return 1; }
        [[ -n "${listed[files/$name]:-}" ]] || { SNAP_ERR="backup $id: copy of present $name missing"; return 1; }
        [[ "$(size "$b/files/$name")" == "$sz" && "$(sha "$b/files/$name")" == "$h" ]] || { SNAP_ERR="backup $id: copy of $name damaged"; return 1; } ;;
      absent)
        [[ "$sz" == - && "$h" == - ]] || { SNAP_ERR="backup $id: wrong absence markers for $name"; return 1; }
        [[ -z "${exists[files/$name]:-}" ]] || { SNAP_ERR="backup $id: copy of absent $name must not exist"; return 1; } ;;
      *) SNAP_ERR="backup $id: unknown state '$st' for $name"; return 1 ;;
    esac
    SNAP_ST[$name]=$st; SNAP_H[$name]=$h
  done
  if [[ "$wd" == 1 ]]; then
    [[ -n "${listed[browser-profiles.tgz]:-}" ]] || { SNAP_ERR="backup predates WebKit lifecycle; use ordinary rollback to preserve current profiles"; return 1; }
    profile_helper verify "$b/browser-profiles.tgz" || { SNAP_ERR="WebKit profile archive failed verification"; return 1; }
    [[ -n "${listed[data.tgz]:-}" ]] || { SNAP_ERR="backup $id holds no data archive"; return 1; }
    gzip -t "$b/data.tgz" 2>/dev/null || { SNAP_ERR="backup $id: data archive damaged"; return 1; }
    local lst; lst="$(tar -tvzf "$b/data.tgz" 2>&1)" || { SNAP_ERR="backup $id: data archive unreadable"; return 1; }
    local ty rest mem lt
    while IFS= read -r line; do
      [[ "$line" =~ ^([-dl])[^\ ]*\ +[^\ ]+\ +[0-9]+\ [0-9-]+\ [0-9:]+\ (.+)$ ]] || { SNAP_ERR="backup $id: unexpected data archive member: ${line:0:80}"; return 1; }
      ty=${BASH_REMATCH[1]} rest=${BASH_REMATCH[2]} mem=${BASH_REMATCH[2]} lt=""
      if [[ $ty == l ]]; then mem=${rest%% -> *}; lt=${rest#* -> }; fi
      [[ "$mem" =~ ^(etc/csqtt-core|var/lib/csqtt-core)(/|$) && ! "$mem" =~ (^|/)\.\.(/|$) ]] || { SNAP_ERR="backup $id: unexpected data archive member: ${mem:0:80}"; return 1; }
      [[ $ty != l || ! ( "$lt" == /* || "$lt" =~ (^|/)\.\.(/|$) ) ]] || { SNAP_ERR="backup $id: data archive symlink leaves its directory: ${mem:0:80}"; return 1; }
    done <<< "$lst"
  fi
}
verify_snapshot() { snap_check "$1" "$2" || die "$SNAP_ERR"; }

ASIDE=""
restore_snapshot() { # after a successful snap_check of $1: fixed MANAGED targets, verified states only. Non-zero on failure.
  local b="$STATE/backups/$1" e name tgt
  for e in "${MANAGED[@]}"; do IFS='|' read -r name tgt <<< "$e"
    case "${SNAP_ST[$name]:-}" in
      present)
        mkd 0755 "$PREFIX" && mkd 0755 "$BIN" || return 1
        if [[ $tgt == "$PKGDIR"/* ]]; then mkd 0700 "$DATA" && mkd 0700 "$DATA/.config" && mkd 0700 "$(dirname "$PKGDIR")" && mkd 0700 "$PKGDIR" || return 1; fi
        cp -p "$b/files/$name" "$tgt.csqtt-rb" || return 1
        [[ "$(sha "$tgt.csqtt-rb")" == "${SNAP_H[$name]}" ]] || return 1
        mv -f "$tgt.csqtt-rb" "$tgt" || return 1 ;;
      absent)
        if [[ -e "$tgt" || -L "$tgt" ]]; then   # was absent before: move the newer file aside, never delete it
          [[ -n "$ASIDE" ]] || { ASIDE="$STATE/backups/$BACKUP_ID/moved-aside"; install -d -m 0700 "$ASIDE" || return 1; }
          mv -f "$tgt" "$ASIDE/$name" || return 1
        fi ;;
      *) return 1 ;;
    esac
  done
  for e in "${MANAGED[@]}"; do IFS='|' read -r name tgt <<< "$e"   # verify the exact recorded state
    if [[ ${SNAP_ST[$name]} == present ]]; then [[ -f "$tgt" && ! -L "$tgt" && "$(sha "$tgt")" == "${SNAP_H[$name]}" ]] || return 1
    else [[ ! -e "$tgt" && ! -L "$tgt" ]] || return 1; fi
  done
  systemctl daemon-reload || return 1
}

stop_own() { # 0 only when the own service is confirmed stopped (or not loaded at all)
  local rc=0 as pid
  systemctl stop "$UNIT" >/dev/null 2>&1 || rc=$?
  as="$(systemctl show -p ActiveState --value "$UNIT" 2>/dev/null)" || as=""
  pid="$(systemctl show -p MainPID --value "$UNIT" 2>/dev/null)" || pid=""
  if [[ ( "$as" == inactive || "$as" == failed ) && "$pid" == 0 ]]; then ((rc == 0)) || log "note: systemctl stop returned $rc, but $UNIT is confirmed $as"; return 0; fi
  log "could not confirm that $UNIT stopped (stop rc=$rc, ActiveState=${as:-?}, MainPID=${pid:-?})"; return 1
}

# ---------- automatic rollback ----------
SWAPPED=0 FRESH=0 SNAP=""
on_error() {
  local rc=$?
  trap - ERR
  ((SWAPPED)) || exit "${rc:-1}"
  log "FAILURE after changes started (rc=$rc): automatic rollback to snapshot $SNAP"
  if ! stop_own; then status "rollback-failed:$SNAP"; log "ROLLBACK_FAILED: $UNIT not confirmed stopped; components left as they are, snapshot $SNAP kept"; exit 4; fi
  if ! snap_check "$SNAP" 0; then status "rollback-failed:$SNAP"; log "ROLLBACK_FAILED: snapshot failed verification ($SNAP_ERR); nothing restored"; exit 4; fi
  if ! restore_snapshot "$SNAP"; then status "rollback-failed:$SNAP"; log "ROLLBACK_FAILED: files could not be restored to snapshot $SNAP"; exit 4; fi
  if ((FRESH)); then
    systemctl disable "$UNIT" >/dev/null 2>&1 || true
    status "rolled-back:$SNAP"; log "ROLLED_BACK: fresh installation removed (credentials/data kept)"; exit 3
  fi
  systemctl start "$UNIT" || true
  if health ""; then status "rolled-back:$SNAP"; log "ROLLED_BACK to the previous version"; exit 3; fi
  status "rollback-failed:$SNAP"; log "ROLLBACK_FAILED: previous version restored but not healthy; see journalctl -u $UNIT"; exit 4
}

# ---------- modes ----------
do_install() {
  verify_bundle; resolve_singbox
  VK_HELPER="$HERE/webkit-lifecycle.py"
  local -a vk_input=()
  [[ -z "$WEBKIT_ARCHIVE" ]] || vk_input=("$WEBKIT_ARCHIVE")
  profile_helper runtime-check "${vk_input[@]}" || die "offline WebKit runtime preflight failed"
  if existing_install; then FRESH=0; log "existing CSQTT Core installation found: update, settings preserved"
  else FRESH=1; log "clean host: fresh installation"
    local port; for port in 1061 1062; do ss -Hlnt "sport = :$port" | grep -q . && die "TCP port $port already in use"; done
  fi
  # An upgrade may keep its own established LAN listener, but must never disturb another service.
  local lan_socket lan_pid
  lan_socket="$(ss -Hlntp 'sport = :1063')"
  lan_pid="$(systemctl show -p MainPID --value "$UNIT" 2>/dev/null || true)"
  if [[ -n "$lan_socket" ]]; then
    [[ "$FRESH" == 0 && "$lan_pid" =~ ^[1-9][0-9]*$ ]] || die "TCP port 1063 for LAN HTTPS already in use"
    if grep -Fv "pid=$lan_pid," <<< "$lan_socket" | grep -q .; then die "TCP port 1063 for LAN HTTPS belongs to another process"; fi
  fi
  (( $(df -Pk /usr/local | awk 'NR==2{print $4}') > 250000 )) || die "less than 250 MB free in /usr/local"
  if [[ "$MODE" == check ]]; then log "CHECK_OK (read-only: nothing was written)"; return 0; fi
  init_state
  trap resume_paused EXIT
  pause_for_data
  new_backup 1; SNAP="$BACKUP_ID"; verify_snapshot "$SNAP" 0   # the snapshot used by the automatic rollback is verified
  # stage every file next to its target and verify it (no visible change yet)
  mkd 0755 "$PREFIX"; mkd 0755 "$BIN"; mkd 0700 "$ETC"; mkd 0700 "$DATA"; mkd 0700 "$DATA/sing-box"; mkd 0700 "$DATA/.config"; mkd 0700 "$(dirname "$PKGDIR")"; mkd 0700 "$PKGDIR"
  local e name rel sz h tgt staged=()
  for e in "${RELEASE[@]}"; do IFS='|' read -r name rel sz h tgt <<< "$e"
    install -m "$([[ $tgt == $BIN/* ]] && echo 0755 || echo 0644)" "$HERE/$rel" "$tgt.csqtt-new"
    [[ "$(sha "$tgt.csqtt-new")" == "$h" ]] || die "staged copy of $name differs"; staged+=("$tgt")
  done
  case $SB_KIND in
    file) install -m 0755 "$SINGBOX_FILE" "$BIN/sing-box.csqtt-new" ;;
    archive) (umask 022; tar -xzOf "$SINGBOX_ARCHIVE" -- "$SB_MEMBER" > "$BIN/sing-box.csqtt-new"); chmod 0755 "$BIN/sing-box.csqtt-new" ;;
  esac
  if [[ $SB_KIND != keep ]]; then [[ "$(sha "$BIN/sing-box.csqtt-new")" == "$SINGBOX_SHA" ]] || die "staged sing-box differs"; staged+=("$BIN/sing-box"); fi
  if ((FRESH)); then write_unit; staged+=("$UNITF"); fi
  if [[ ! -e "$ENVF" ]]; then
    local pw; pw="$(od -An -N32 -tx1 /dev/urandom | tr -d ' \n')"; [[ ${#pw} -eq 64 ]] || die "cannot generate a panel password"
    (umask 077; printf 'CSQTT_WEB_USER=admin\nCSQTT_WEB_PASS=%s\n' "$pw" > "$ENVF.csqtt-new"; mv -f "$ENVF.csqtt-new" "$ENVF")
    (umask 077; printf 'CSQTT Core panel: https://<local-IP>:1063/\nVerify the HTTPS fingerprint in journalctl -u csqtt-core.\nUser: admin\nPassword: %s\nKeep this file private.\n' "$pw" > "$CRED_NOTE")
    log "panel credentials generated: $CRED_NOTE (root only, not printed)"
  else
    grep -Eq '^(CSQTT_WEB_PASS|LALUNE_PANEL_PASSWORD)=.+' "$ENVF" || die "$ENVF has no panel password; refusing to continue"
    log "panel.env kept unchanged"
  fi
  # switch: stop own service, rename each staged file (atomic per file), start
  if ((FRESH == 0)) && ! stop_own; then   # no component is changed until the stop is confirmed
    rm -f "${staged[@]/%/.csqtt-new}"; systemctl start "$UNIT" >/dev/null 2>&1 || true
    status "refused:$SNAP"; die "update refused: $UNIT could not be stopped; no component was changed (snapshot $SNAP kept)"
  fi
  profile_helper runtime-install "${vk_input[@]}"
  [[ ! -L "$STATE/webkit-lifecycle.py.new" && ! -L "$STATE/webkit-lifecycle.py" ]] || die "unsafe helper destination"
  install -m 0600 "$VK_HELPER" "$STATE/webkit-lifecycle.py.new"
  mv -fT "$STATE/webkit-lifecycle.py.new" "$STATE/webkit-lifecycle.py"
  trap on_error ERR
  SWAPPED=1; status "applying:$SNAP"
  local i=0
  for tgt in "${staged[@]}"; do
    mv -f "$tgt.csqtt-new" "$tgt"; i=$((i+1))
    [[ "${CSQTT_INSTALL_LAB_FAULT:-}" != mid-swap || $i != 3 ]] || { log "lab fault injection: mid-swap after $i of ${#staged[@]} files"; false; }
  done
  [[ "${CSQTT_INSTALL_LAB_FAULT:-}" != after-swap ]] || { log "lab fault injection: after-swap"; false; }
  systemctl daemon-reload
  ((FRESH == 0)) || systemctl enable "$UNIT" >/dev/null 2>&1
  systemctl start "$UNIT"
  health "$EXPECT_LABEL" 1
  trap - ERR; SWAPPED=0; PANEL_PAUSED=0
  { echo "installed $(date -u +%FT%TZ) snapshot=$SNAP"; for e in "${MANAGED[@]}"; do IFS='|' read -r name tgt <<< "$e"; [[ -f $tgt ]] && echo "$(sha "$tgt")  $tgt"; done; } > "$STATE/installed.txt"
  status "success:$SNAP"
  log "INSTALL_OK ($([[ $FRESH == 1 ]] && echo fresh || echo update)); previous state: snapshot $SNAP; rollback: $0 --rollback $SNAP"
}

rb_fail() { status "rollback-failed:$1"; log "ROLLBACK_FAILED: $2"; exit 4; }
do_rollback() {
  init_state
  VK_HELPER="$STATE/webkit-lifecycle.py"
  [[ -n "$BACKUP_ID" ]] || BACKUP_ID="$(cat "$STATE/last-backup" 2>/dev/null || true)"
  local target="$BACKUP_ID" b="$STATE/backups/$BACKUP_ID" was_active=0
  [[ -n "$target" ]] || die "backup not found: <none>"
  verify_snapshot "$target" "$WITH_DATA"                 # strict, incl. copies and data.tgz; refuse before any change
  ! systemctl is-active -q "$UNIT" || was_active=1
  trap resume_paused EXIT
  if ((WITH_DATA)); then pause_for_data; fi
  new_backup "$WITH_DATA"; local pre="$BACKUP_ID"
  log "rollback to $target (current state saved as $pre)"
  if ! stop_own; then
    ((was_active == 0)) || systemctl start "$UNIT" >/dev/null 2>&1 || true
    status "refused:$target"; die "rollback refused: $UNIT could not be stopped; nothing was restored (current state saved as $pre)"
  fi
  status "rollback:$target"
  SWAPPED=1
  if ((WITH_DATA)); then
    local aside="$STATE/backups/$pre/replaced-data"
    local stage
    stage="$(mktemp -d "$aside.stage.XXXXXXXX")" || { SWAPPED=0; die "cannot stage data restoration"; }
    if ! tar -C "$stage" -xzpf "$b/data.tgz"; then
      rm -rf -- "$stage"
      SWAPPED=0; die "data archive could not be staged; live data untouched"
    fi
    install -d -m 0700 "$aside" || rb_fail "$target" "cannot create $aside"
    if [[ -d $ETC ]]; then mv "$ETC" "$aside/etc-csqtt-core" || rb_fail "$target" "could not move $ETC aside"; fi
    if [[ -d $DATA ]]; then mv "$DATA" "$aside/var-lib-csqtt-core" || rb_fail "$target" "could not move $DATA aside (replaced data so far in $aside)"; fi
    if [[ -d "$stage/etc/csqtt-core" ]]; then mv -T "$stage/etc/csqtt-core" "$ETC" || rb_fail "$target" "failed to restore configuration"; fi
    if [[ -d "$stage/var/lib/csqtt-core" ]]; then mv -T "$stage/var/lib/csqtt-core" "$DATA" || rb_fail "$target" "failed to restore panel data"; fi
    rm -rf -- "$stage"
    profile_helper restore "$b/browser-profiles.tgz" || rb_fail "$target" "could not restore WebKit profiles; previous data retained in $aside and the profile snapshot $pre"
    log "data and WebKit profiles restored from $target (replaced data moved to $aside)"
  fi
  restore_snapshot "$target" || rb_fail "$target" "files could not be restored to $target"
  if [[ ${SNAP_ST[controller]} == present ]]; then
    systemctl enable "$UNIT" >/dev/null 2>&1 || true; systemctl reset-failed "$UNIT" >/dev/null 2>&1 || true; systemctl start "$UNIT" || true
    health "" || rb_fail "$target" "restored version is not healthy; see journalctl -u $UNIT"
  else
    systemctl disable "$UNIT" >/dev/null 2>&1 || true; log "snapshot $target was taken on a clean host: CSQTT Core is now not installed (data kept)"
  fi
  status "rolled-back:$target"; log "ROLLBACK_OK to $target (all 7 managed files match the snapshot)"
}

do_uninstall() {
  existing_install || die "CSQTT Core is not installed"
  init_state
  VK_HELPER="$STATE/webkit-lifecycle.py"
  trap resume_paused EXIT
  pause_for_data
  new_backup 1; local b="$STATE/backups/$BACKUP_ID"
  verify_snapshot "$BACKUP_ID" 0
  if ! stop_own; then status "refused:$BACKUP_ID"; die "uninstall refused: $UNIT not confirmed stopped; components unchanged"; fi
  systemctl disable "$UNIT" >/dev/null 2>&1 || { status "uninstall-failed:$BACKUP_ID"; die "uninstall refused: could not disable $UNIT; components unchanged"; }
  SWAPPED=1
  if ((PURGE)); then
    profile_helper purge || { SWAPPED=0; systemctl enable "$UNIT" >/dev/null 2>&1 || true; die "could not remove WebKit profiles; panel files were not moved"; }
    log "active WebKit profiles removed; protected local snapshots retained, including the snapshot from this operation"
  fi
  install -d -m 0700 "$b/removed"
  local e name tgt; for e in "${MANAGED[@]}"; do IFS='|' read -r name tgt <<< "$e"; [[ ! -e "$tgt" ]] || mv -f "$tgt" "$b/removed/$name"; done
  systemctl daemon-reload
  if ((PURGE)); then [[ ! -d $ETC ]] || mv "$ETC" "$b/removed/etc-csqtt-core"; [[ ! -d $DATA ]] || mv "$DATA" "$b/removed/var-lib-csqtt-core"; [[ ! -f $CRED_NOTE ]] || mv "$CRED_NOTE" "$b/removed/"; fi
  status "uninstalled:$BACKUP_ID"
  log "UNINSTALL_OK: managed files moved to $b/removed$([[ $PURGE == 1 ]] && echo '; settings/data moved too' || echo '; settings and data kept in place'); restore: $0 --rollback $BACKUP_ID$([[ $PURGE == 1 ]] && echo ' --with-data')"
}

if [[ "$MODE" = verify-bundle-only ]]; then verify_bundle; exit 0; fi
preflight
case "$MODE" in
  install|check) do_install ;;
  rollback) do_rollback ;;
  uninstall) do_uninstall ;;
  list) if [[ -d "$STATE/backups" ]]; then for d in "$STATE/backups"/*/; do printf '%s %s\n' "$(basename "$d")" "$([[ -f $d/FORMAT ]] && cat "$d/FORMAT" || echo 'legacy (incomplete: no component snapshot)')"; done; cat "$STATE/last-status" 2>/dev/null || true; fi ;;
esac
