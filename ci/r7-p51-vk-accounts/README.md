# VK accounts (R7-P5.1)

Applies only to the controller, installer and WebKit lifecycle helper. Existing
account is slot 1, with its original files. Slot 2 has two fixed private WebKit
directories (Manual and Auto VK) and two separate mode-specific token files.
No VK ID consent or provider identity is inferred from a browser profile.
Cards do not read provider pages, cookies or credentials to obtain identity.
Native site login is unchanged. The existing permission gate still governs
obtaining a token; the offline manual import remains available.

Only one account is active for this controller. Close the browser and stop the
tunnel before changing it. Stale tabs cannot perform token/browser/tunnel writes
for a different active slot. No new account is selected automatically.

Reconstruct the committed source with `bash ci/r7-p51-vk-accounts/reconstruct.sh`.
Use the ARM64 candidate from the matching CI run and its independently
verified digest to assemble an offline update:

```sh
python3 ci/r7-p51-vk-accounts/assemble_bundle.py BASE ARM64_CONTROLLER OUT \
  --binary-sha256 CONTROLLER_SHA256 --commit CI_COMMIT
```

Record its printed manifest hash independently. Verify before installing:
`OUT/install-csqtt-core.sh --verify-bundle-only --bundle-sha256 HASH`.
Proceed to `--check` and an isolated ARM64 update/rollback before production.
The pinned existing WebKit runtime and original Rust/sing-box payloads are not rebuilt.
Ordinary rollback preserves both accounts. P5.1 without this overlay only uses
its original slot 1 paths, and its UI does not show slot 2. Prefer the updated
installer helper for rollback and purge because it recognizes all four profiles.
Data-restoring rollback restores the selected private snapshot, including
absence of slot 2 in pre-upgrade snapshots. Uninstall with retained data keeps
both accounts; purge removes the active files but keeps protected local backups.

The account cards are the only authorization / token entry points. “Get
token” opens browser OAuth only when the server confirms the existing
approval; otherwise it opens/focuses the existing token import for the
active mode and explains the prerequisite. This UI change does not enable
provider access, change the scope or replace saved tokens.

“Получить токен” opens a same-origin tab for the selected account. This is a
one-time browser handoff containing only the account number and mode. The
existing authorized flow displays the result only after “Показать токен”; no
token is put in the URL or saved by the copy tab. If token issuance is not
configured, the tab explains why; importing an existing token remains possible
in the original tab. The browser test uses a synthetic result, not live VK.
