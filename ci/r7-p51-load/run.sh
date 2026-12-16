#!/usr/bin/env bash
# Run only under sudo unshare --net. No real network, no host route changes.
set -euo pipefail
test "$(readlink /proc/self/ns/net)" != "$(readlink /proc/1/ns/net)"
test "$(ip -o link show | wc -l)" = 1
test -d /sys/class/net/lo
test ! -e /sys/class/net/csqtt0 || { echo "unexpected csqtt0"; exit 1; }
fixture="$(realpath "$1")"
binary="$(realpath "$2")"
work="$(mktemp -d)"
tp="" dp=""
cleanup() {
  for pid in "$tp" "$dp"; do
    if [[ -n "$pid" ]]; then kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true; fi
  done
  rm -rf -- "$work"
}
trap cleanup EXIT
unshare --net -- python3 "$fixture" TUN "$work" & tp=$!
unshare --net -- python3 "$fixture" DECOY "$work" & dp=$!
await_file() {
  for _ in $(seq 1 100); do [[ -f "$1" ]] && return; sleep .1; done
  echo "fixture did not start: $1"; exit 1
}
await_file "$work/TUN.ns"; await_file "$work/DECOY.ns"
test "$(cat "$work/TUN.ns")" = "$tp"
test "$(cat "$work/DECOY.ns")" = "$dp"
test "$(readlink "/proc/$tp/ns/net")" != "$(readlink /proc/self/ns/net)"
test "$(readlink "/proc/$dp/ns/net")" != "$(readlink /proc/self/ns/net)"
test "$(readlink "/proc/$tp/ns/net")" != "$(readlink /proc/1/ns/net)"
test "$(readlink "/proc/$dp/ns/net")" != "$(readlink /proc/1/ns/net)"
ip link set lo up
ip link add csqtt0 type veth peer name tunpeer
ip link add decoy0 type veth peer name decoypeer
ip link set tunpeer netns "$tp"
ip link set decoypeer netns "$dp"
ip addr add 198.18.1.1/24 dev csqtt0
ip addr add 198.19.1.1/24 dev decoy0
ip link set csqtt0 up
ip link set decoy0 up
nsenter -t "$tp" -n ip link set lo up
nsenter -t "$tp" -n ip link set tunpeer up
nsenter -t "$tp" -n ip addr add 198.18.1.2/24 dev tunpeer
nsenter -t "$dp" -n ip link set lo up
nsenter -t "$dp" -n ip link set decoypeer up
nsenter -t "$dp" -n ip addr add 198.19.1.2/24 dev decoypeer
for spec in "$tp:tunpeer" "$dp:decoypeer"; do
  pid="${spec%:*}"; dev="${spec#*:}"
  nsenter -t "$pid" -n ip addr add 203.0.113.53/32 dev "$dev"
  nsenter -t "$pid" -n ip addr add 203.0.113.80/32 dev "$dev"
done
# Asymmetric synthetic routing requires disabling strict reverse-path filtering
# only on the newly created interfaces in this disposable namespace.
for scope in all csqtt0 decoy0; do sysctl -qw "net.ipv4.conf.$scope.rp_filter=0"; done
ip route add default via 198.19.1.2 dev decoy0
ip route add default dev csqtt0 table 202
touch "$work/configured"
await_file "$work/TUN.ready"; await_file "$work/DECOY.ready"
CSQTT_P51_LOAD=1 GOMAXPROCS=1 CSQTT_P51_DATA_PLANE=1 CSQTT_P51_FIXTURE_DIR="$work" "$binary" -test.v -test.run '^TestR7P51DataPlaneIsolated$' -test.timeout=3m
