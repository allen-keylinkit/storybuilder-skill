# Project format v1

The CLI uses an intentionally small, portable schema that future Mythiverse imports can adapt to. No production connector is implemented.

- project.json: schema_version, project_id (UUID), title.
- events/00000001.json etc.: append-only event records. seq, prev (SHA-256 of previous event JSON bytes or null), kind, sha256, bytes, schema_version; type-specific fields. Captures carry role, status and filename. Scene events carry id, order, origin, optionally source_event and source_start. Lock events carry id and scene. Canon/bible events carry id. Unlock events carry id and exact approval object. Production events carry id (format) and manuscript_sha256. Gap events store a textual gap report. Every content reference points into objects/.
- objects/SHA256: exact bytes, content-addressed (including raw import files, entire messages and all previous draft variants). Never edit in place.
- manuscript/scenes/ID.md and manuscript/master.md: generated full selected scene text and master, in order, separated by two newlines. Canon/ID.md and bible/ID.md: current approved documents. production/FORMAT.md: current selected master. All are materialized and committed. Do not edit generated views directly; preserve new versions through CLI.
- Git history: immutable events/objects plus changing derived views. Local checkpoint compares working file manifest with actual commit. Remote sync verifies actual remote head and managed bytes via fresh clone. JSON receipts are external to the commit, avoiding a self-referential commit hash.
- Capture record provenance is limited to supplied file bytes and metadata, not inaccessible provider internals. The hash chain detects missing/reordered/modified events but is not a digital signature; a malicious party controlling the entire history can rewrite it. Protect branches, independent backups and receipts.

Expected scene list is a JSON array of IDs, derived from the author's source inventory. A present ID does not guarantee complete prose; exact source slice verification and author review remain necessary. Content completeness is distinct from preservation integrity. Never state that all historical messages are captured without evidence.

For large media use owner-approved storage plus a captured inventory (asset ID, digest, byte length, location, version, license, consent, linked script cue). The current CLI stores supplied files as Git objects, not Git LFS or external storage; confirm size limits before importing large assets. Export a bundle plus independently backed-up external media. A bundle can include prior sensitive drafts: only share with explicitly authorized parties. Deletion from working tree does not erase Git history.
