#!/usr/bin/env bash
# Run only inside a dedicated network namespace, with no egress.
set -Eeuo pipefail
trap 'printf "ARM64 smoke assertion failed on line %s\n" "$LINENO" >&2' ERR
binary="$(readlink -f "$1")"
work="$(mktemp -d)"
pid=''
cleanup(){ if [[ -n "$pid" ]];then kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true;fi; rm -rf -- "$work"; }
trap cleanup EXIT
umask 077
export HOME="$work/home" XDG_CONFIG_HOME="$work/config" LALUNE_PANEL_USER=admin LALUNE_PANEL_PASSWORD=fixture-password-no-real-use
unset CSQTT_VK_CLIENT_ID CSQTT_VK_REDIRECT_URI CSQTT_VK_SCOPE CSQTT_VK_APPROVED_SCOPE CSQTT_VK_CALLS_APPROVED
mkdir -p "$HOME" "$XDG_CONFIG_HOME"
ip link set lo up
test -z "$(ip route show default)"
route="$(ip route show table all)"
start(){
 "$binary" >"$work/controller.log" 2>&1 & pid=$!
 for i in {1..30}; do
  if [[ -f "$XDG_CONFIG_HOME/csqtt-core/lan-https.pem" ]] && openssl x509 -in "$XDG_CONFIG_HOME/csqtt-core/lan-https.pem" -out "$work/cert.pem" && curl --noproxy '*' --cacert "$work/cert.pem" -sSf -o /dev/null https://127.0.0.1:1063/login 2>/dev/null; then return; fi
  kill -0 "$pid"
  sleep .3
 done
 cat "$work/controller.log" >&2
 return 1
}
stop(){ kill "$pid"; wait "$pid"; pid=''; }
base=https://127.0.0.1:1063
curl_panel(){ curl --noproxy '*' --cacert "$work/cert.pem" -sS "$@"; }
login(){
 code="$(curl_panel -c "$work/cookie" -o /dev/null -w '%{http_code}' -H "Origin: $base" --data "username=admin&password=$LALUNE_PANEL_PASSWORD" "$base/auth/login")"
 test "$code" = 303
}
start
test "$(curl_panel -o /dev/null -w '%{http_code}' "$base/api/vk/auto-config")" = 401
login
curl_panel --fail -b "$work/cookie" "$base/api/vk/auto-config" | jq -e '.stage=="unconfigured" and (.canAuthorize|not)' >/dev/null
test "$(curl_panel -o /dev/null -w '%{http_code}' -b "$work/cookie" -H "Origin: $base" -X POST "$base/api/vk/browser/start?source=autoVk&action=auto-authorize&account=1")" = 409
curl_panel --fail -b "$work/cookie" -H "Origin: $base" -H 'Content-Type: application/json' --data '{"clientId":"123456","origin":"https://panel.example.test"}' "$base/api/vk/auto-config?account=1" | jq -e '.stage=="configured" and .redirectURI=="https://panel.example.test/api/vk/auto/callback" and (.callsVerified|not) and (.transportVerified|not)' >/dev/null
test "$(stat -c '%a' "$HOME/.la-lune/vk-auto-id/session.json")" = 600
curl_panel --fail -b "$work/cookie" "$base/api/settings" | jq '.authMode = "autoVk"' > "$work/settings.json"
curl_panel --fail -b "$work/cookie" -H "Origin: $base" -H 'Content-Type: application/json' --data-binary @"$work/settings.json" "$base/api/settings" | jq -e '.ok' >/dev/null
stop
start
login
curl_panel --fail -b "$work/cookie" "$base/api/settings" | jq -e '.authMode=="autoVk"' >/dev/null
for path in connect reconnect; do
 test "$(curl_panel -o "$work/refusal" -w '%{http_code}' -b "$work/cookie" -H "Origin: $base" -H 'Content-Type: application/json' --data '{"id":1}' "$base/api/vpn/$path?account=1")" = 409
 grep -Fq 'Calls API и TURN не подтверждены' "$work/refusal"
done
echo 'PASS: local Auto mode without a provider token survives restart; direct connect and reconnect are denied without launching transport'
curl_panel --fail -b "$work/cookie" "$base/api/vk/auto-config" | jq -e '.clientId=="123456" and .stage=="configured" and (.hasLocalToken|not)' >/dev/null
test "$(curl_panel -o /dev/null -w '%{http_code}' -b "$work/cookie" "$base/api/vk/auto/callback")" = 410
test "$(ip route show table all)" = "$route"
if ss -H -lntu | grep -Eq ':(47000|47002)\b'; then echo 'Unexpected Deploy port' >&2; exit 1; fi
stop
echo 'PASS: isolated ARM64 process start/restart, HTTPS session, persisted configuration, no egress, routes and reserved server ports unchanged'
