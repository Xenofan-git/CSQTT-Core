# AGENTS.md

## Deploy Manager Core10 acceptance (2026-12-06)

- Do not enable production approval, publish a release, or infer admission from a successful install. Keep `componentsCore.approved` and the canonical `labAdmissionReviewed` false. The owner authorized a separate, bounded lab build only. Preserve the refusal to install, update, or reinstall Core next to `csqtt25`.
- Test with the exact packaged installer and architecture-specific SHA-256 pins, using an isolated KVM guest and independently verified SSH key, machine ID, and network boundary. Re-prove the boundary before every mutation. Never use a real host or production credential as a fixture.
- The initial ARM64 installer passed the standalone lifecycle on a disposable guest. Earlier isolated SSH/SFTP and simulated UI results are superseded by the real Chromium results below.
- The previously pinned Core10 ELF takes stock CSQTTR's loopback TCP 46004. Keep diagnostic listeners out of the default profile; verify both IP families and demonstrate concurrent stock and Core service behavior with final binaries before admission.
- Keep Manual and Auto VK modes; keep Auto API disabled without dropping the source. Never use a third-party VK ID or assume synthetic DTLS/SRTP traffic proves real VK calls. The upstream GETCONF recovery assertions passed against the installed ARM64 build with a fixture that withheld the protected reply, not the handshake.

### T6 recovery and acceptance sequence

- Keep compilation and KVM acceptance mutually exclusive. Build one architecture at a time with bounded CPU and memory and disk-backed scratch space; stop on resource pressure or a change in production service health. Keep the interrupted build log distinct from the resumed build log.
- Treat recovery, build verification, and functional acceptance as separate milestones. Do not refresh artifact pins until the exact output digests and binary architectures are verified. Test the final ARM64 artifact for absence of legacy listeners before any coexistence run.
- For coexistence, record the stock processes, live connections, configuration/database digests, interfaces, routes, marks and firewall rules before and after each Core operation. If the current `csqtt25` safety gate refuses mutation, record that refusal. Do not remove the production protection to produce a passing test.
- Evidence from direct installer runs or mocked browser responses cannot close the web-panel lifecycle requirement. Use a disposable guest and test-only credentials for the real browser and actual SSH/SFTP path; keep release and deployment disabled until the owner has reviewed the results.

### ARM64 lab results and microSD pacing

- The final Core10 ARM64 candidate coexisted with 2.5.0 and 2.5.3 in one KVM guest. CSQTTR 2.5.3 used its own TUN interface; Core used only its designated default UDP/TCP ports. The standalone installer lifecycle left both stock processes, their TUN addresses and stored files unchanged at every checkpoint. Do not equate this evidence with Deploy-tab acceptance or claim coverage of the reserved `csqtt25` management layout.
- Reuse the verified three-architecture candidate packages; do not rebuild them just to repeat a completed step. Compile away from the microSD when possible, and never overlap a T6 compile with KVM. Keep guarded work in a dedicated cgroup with low CPU/I/O weight, nice and idle I/O priority.
- For short I/O pressure events, pause only the isolated VM cgroup and resume with hysteresis. Keep disk, RAM, thermal and production-state hard stops, as well as a bounded freeze deadline. If a VM pause overlaps a time-sensitive test, quarantine that result and repeat only the affected test.
- Save checksums and evidence before advancing. Browser lifecycle, GETCONF recovery, connection continuity and real VK authorization must be reported independently.

### Web gate and rollback checkpoint

- Keep the stock `csqtt25` refusal: the real installer rejected an update on the reserved layout without changing the existing Core PID, binary or database. A separate deliberately failed activation restored the verified Core binary, service unit, config and database, and the HTTPS panel returned successfully.
- The recovery launcher accepts only the pinned namespace/TAP profile and verifies the live QEMU process in that namespace, active host resource guard, package hashes, SSH fingerprint and machine identity. Treat a passing `--check-only` launcher run and the clean/ready/TUN guest proofs as evidence of containment, not as a working browser lifecycle.
- Do not change the lab review flag without an explicit owner decision. Any approved browser cycle must use a separate isolated lab controller and leave the production approval flag false. Use the already accepted Rust ELFs, and run time-sensitive stages one at a time.

### Real browser lifecycle checkpoint

- Real Chromium on the isolated ARM64 stand confirmed install, Core9-to-Core10 update, reinstall and removal. The update preserved the environment and database byte-for-byte; removal left retained data in place. A subsequent reinstall after ordinary removal confirmed an existing owner subscription identifier was unchanged. Do not equate this evidence with approval for a working system.
- The first removal/return cycle after a clean installation exposed a startup defect: the server writes a blank owner subscription identifier on first start, then generates it on the next start. The verifier correctly refused to confirm identical retained state. Initialize that identifier before the first database save, preserve every existing nonempty identifier, and keep the verifier strict. Recheck a fresh database through the actual browser and retain evidence of both outcomes.
- T6 stood down after hashing the results; production state was unchanged. Reuse earlier acceptance evidence where applicable, but pin and exercise any newly built artifact before it is treated as accepted. ARM64 long soak, live AMD64/ARMv7 and real VK calls are not established by this checkpoint.

### Owner subscription fix: verified ARM64 lab candidate

- The final lab ARM64 server persists a fresh owner subscription UUID before its first database save and does not rotate existing IDs. The SQLite restart regression and the existing repair regression both passed. The retained-state verifier stayed strict.
- On the isolated T6 guest, Chromium passed fresh reinstall, uninstall with retention, installation against the removed instance, and update from the exact older Core9. The owner UUID, synthetic client's credentials and identifier, and saved server metadata were independently unchanged after removal, return, and update. The update also kept the env file and SQLite database byte-identical.
- The final ARM64 binary passed the upstream GETCONF timeout/recovery assertion with the isolated reply-loss fixture. The three-instance smoke confirmed the configured HTTPS and UDP/TCP listeners plus three distinct TUN links. This was not a long soak or proof of per-flow coexistence.
- Keep the stock `csqtt25` refusal and the namespace preflight. Stock smoke enabled IPv6 forwarding **inside the guest**; the guard refused the next Deploy preflight until the expected guest network baseline was restored. The host namespace continued to have no egress. Never bypass these checks for a successful UI result.
- Final ARM64 server SHA-256 `2a6bee911c7c4585881bf042dc12aa3da8f6c5c39c677bb568b79c9a808c40c8`. AMD64 and ARMv7 have verified build artifacts only; real VK and long soak are not confirmed. Production approval, the canonical lab review flag and release publication remain closed.

### Integrated production-preparation candidate (production NO-GO)

- Carry forward the verified Core10 owner-ID source and exact release ELFs: ARM64 `2a6bee911c7c4585881bf042dc12aa3da8f6c5c39c677bb568b79c9a808c40c8`, AMD64 `dcf8583a1ca9dad442f47828c2553c9a21d1a12e5d5c3b176f5a5d06ceb9fa80`, ARMv7 `3a0d5744d1704d303f2bd3b163dc838fc392e0ddcb210d9d4e783ca47d4995f5`. Independent launcher pins must be refreshed from the verified artifacts before any future integrated KVM run; do not weaken package checking.
- The combined ARM64 controller was built off T6. Its exact bytes passed the seven-tab Chromium smoke on isolated loopback, the default-off Deploy check and noVNC asset serving. Preserve the nil-core WebKit registration fix and the mode choices. Native WebKit display/cleanup on this combined artifact and complete field routing were not proven by this smoke.
- Admission class is fixed by the authorized manager. If production authorization is revoked, expires or is replaced before mutation, the installer and secret-path operation must refuse, never fall back to lab authorization. Keep both canonical approval flags closed. The exact stock `csqtt25.service` condition remains a refusal, not a claimed coexistence result.
- AMD64 native and ARMv7 emulated returned `CSQTT-WIRE-3`; they have not passed systemd/TUN lifecycle. For the new installer, read-only packaging checks passed for the exact archive and rejected both wrong trust hash and tampered bytes. Final KVM install/rollback/soak are pending; T6 was below the existing minimum free-space threshold. Do not reduce the microSD safety reserve. Do not use prior ARM64 lab results as acceptance of the combined installer or actual VK calls.

## 2026-12-06 — CHATGPT_T6_SAFE_CACHE_CLEANUP
- Owner requested disk cleanup for final integrated Core10 lab acceptance. T6 free space 5599 -> 6611 MiB; net recovered 1036088 KiB, reserve 979 MiB above 5632 MiB floor. Removed old sidebar Go module cache, redundant task88 Go1.26.10 toolchain (retained task89 matching go executable), root Go build cache, regenerable APT binary caches. Current task89 toolchain/module cache and WebKit build cache retained. No VM/build running, no-heavy-overlap lock held, low-priority cleanup. Integrated controller checksum verified, WebKit rootfs/archive retained, all four production service PIDs/states/restart counters unchanged. No deployment, admission change, or release. Remaining acceptance can proceed under unchanged resource guards.
