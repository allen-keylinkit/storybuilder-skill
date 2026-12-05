# Story Builder 0.2.0

- Canonical install path: skills/storybuilder-skill/ only; root is a compatibility mirror. Both skill instructions and safety policies match.
- MIT software license and standalone terms; no mandatory platform account.
- Synthetic individual-character examples replace novel-specific production examples in current files; historical commits unchanged.
- New cast/annotate/validate-production commands reject malformed structured records, duplicate identities/profiles, merged names, wrong source hashes, invalid spans, unknown speakers and changed spoken text. Audit flags missing/stale/incomplete/unresolved sidecars without blocking manuscript edits.
- Complete research capture guidance uses --status complete; validated annotations are separate events.
- Installed tests included and CI checks mirror parity and runs installed copy. Automatic tagging, semantic attribution, full asset checks and final rendering gates remain unimplemented.
- Current test evidence: see GitHub Actions for this release commit. No directory approval or host-specific end-to-end certification claimed.

# Story Builder 0.1.0

First executable skill release. Agent Skills instructions, creative and production guidance, a Python/Git CLI, resumable normalized JSONL migration, byte-level source provenance, append-only project history, selected manuscript/canon/bible views, literal passage locks, source-pinned production masters, missing-scene audit, non-forced remote sync with independent clone verification, and Git bundle export/restore.

Automated preservation suite: ten synthetic tests passed on Ubuntu with Python 3.10 and 3.13 at code/test commit 57b29f3d15867a1bb0c56269446ab4f7f608ef4c. Run evidence: https://github.com/allen-keylinkit/storybuilder-skill/actions/runs/47504597625 . Documentation and templates were added after that code/test run.

Limits: host-specific installation and automatic chat capture not tested; no provider-specific export parser, live TTS/rendering, managed Gitea service or Mythiverse connector yet. Local bare Git remote tested; real GitHub/Gitea authentication and network behavior require integration tests. No private creative source included. No explicit software distribution license selected by repository owner.
