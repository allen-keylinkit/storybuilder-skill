# Story Builder 0.2.2

- Preserve legacy casts that fail current validation rules. Audit reports invalid_cast and blocks structural production validation, not drafting, capture, checkpoint, export, sync or cast correction.
- Keep storage integrity failures fatal. No schema migration or destructive rewriting of history.
- Reject semicolon, pipe and standalone 'with' joined-name patterns in new cast submissions; document heuristic limitations and editorial review.
- Add a real upgrade regression using the exact historical 0.2.0 CLI from commit 83a31811160c05d11c07c44ab32174261f439df3, including export/restore, remote sync, cast repair, annotation refresh and historical byte preservation. Add separator and corruption regressions. Historical CLI is a synthetic test fixture only, not a supported production executable.
- CI tests the installed canonical skill; see current workflow results for release evidence.

# Story Builder 0.2.1

- Reject comma-delimited character names by default; permit explicitly author-confirmed single-person names with a reason.
- Allow intentionally same-name individuals only with author confirmation and unique disambiguation; unique IDs and profile isolation still enforced.
- Report missing voice profiles for speaking segments and block structural validation until assigned.
- Report every non-whitespace nonspoken source range; block unreviewed omissions. Intentional exclusions require recorded explicit approval bound to scene hash and exact byte range. A scene-level reviewed flag is insufficient.
- Four new regression cases cover the reported defects, including stale or invalid approvals and draft preservation. Author confirmation fields record asserted approvals; they are not cryptographic human authentication. No automatic semantic attribution or final render validation claim.
- README links to current workflow runs. Project schema remains v1; existing records with newly ambiguous names may require correction before validation. Manuscript data is not rewritten.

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
