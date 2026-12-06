# AGENTS.md

## Deploy Manager Core10 acceptance (2026-12-06)

- Do not enable production approval, publish a release, or infer admission from a successful install. Keep `componentsCore.approved` and `labAdmissionReviewed` false pending independent review. Preserve the refusal to install, update, or reinstall Core next to `csqtt25`.
- Test with the exact packaged installer and architecture-specific SHA-256 pins, using an isolated KVM guest and independently verified SSH key, machine ID, and network boundary. Re-prove the boundary before every mutation. Never use a real host or production credential as a fixture.
- The initial ARM64 installer passed the standalone lifecycle on a disposable guest. Real SSH/SFTP and the browser UI with synthetic responses were tested separately; this is not yet a full operation initiated by the deployed web panel.
- The previously pinned Core10 ELF takes stock CSQTTR's loopback TCP 46004. Keep diagnostic listeners out of the default profile; verify both IP families and demonstrate concurrent stock and Core service behavior with final binaries before admission.
- Keep Manual and Auto VK modes; keep Auto API disabled without dropping the source. Never use a third-party VK ID or assume synthetic DTLS/SRTP traffic proves real VK calls. The upstream GETCONF recovery test still needs a fixture that distinguishes handshake traffic from the delayed reply.
