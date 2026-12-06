# AGENTS.md

## Deploy Manager Core10 acceptance (2026-12-06)

- Do not enable production approval, publish a release, or infer admission from a successful install. Keep `componentsCore.approved` and `labAdmissionReviewed` false pending independent review. Preserve the refusal to install, update, or reinstall Core next to `csqtt25`.
- Test with the exact packaged installer and architecture-specific SHA-256 pins, using an isolated KVM guest and independently verified SSH key, machine ID, and network boundary. Re-prove the boundary before every mutation. Never use a real host or production credential as a fixture.
- The initial ARM64 installer passed the standalone lifecycle on a disposable guest. Real SSH/SFTP and the browser UI with synthetic responses were tested separately; this is not yet a full operation initiated by the deployed web panel.
- The previously pinned Core10 ELF takes stock CSQTTR's loopback TCP 46004. Keep diagnostic listeners out of the default profile; verify both IP families and demonstrate concurrent stock and Core service behavior with final binaries before admission.
- Keep Manual and Auto VK modes; keep Auto API disabled without dropping the source. Never use a third-party VK ID or assume synthetic DTLS/SRTP traffic proves real VK calls. The upstream GETCONF recovery test still needs a fixture that distinguishes handshake traffic from the delayed reply.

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
