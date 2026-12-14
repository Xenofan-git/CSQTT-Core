# R7-P4 candidate on the exact R7-P3 baseline

This CI branch validates the unchanged pinned R7-P3 controller sources (controller build snapshot SHA256 1979f1f9b062b519c13bce59cde4fa5a04dedbb1dd602df1376bcf1b3c9de9cd) and R7-P4 installer lifecycle. The controller shipped in the P4 offline candidate is unchanged from the accepted P3 artifact, SHA256 3a2ae15f44733cfc3e150a024ddd1a547f4c26128cd1f833f85828fe4e9c87cb. Rebuild metadata differs in CI; the CI rebuild is not substituted into the pack.

Use the protected local profile data policy and the independently pinned WebKit archive (SHA256 664dafc082eaa50e6ca4f6cd554368529bca301e65385425ab5189e18437fc59). No browser data, login, calls, release, or production update in CI. Practical Debian ARM64 KVM results are tracked separately.
