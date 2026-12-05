# Workflows and command reference

All commands below assume the installed `skills/storybuilder-skill/` directory is current. Use absolute paths if your host runs elsewhere. Python 3.10+ and Git are required. The author must configure Git identity (git config user.name and user.email, locally or globally). Use an author-owned, dedicated repo; never use an unrelated working tree. CLI commands print JSON receipts and exit nonzero on errors. The file argument is the exact data to preserve; never pass secrets.

## New idea / live creative session

```sh
python scripts/storybuilder.py init /path/to/story --title "The Garden Gate"
python scripts/storybuilder.py capture /path/to/story /path/to/user.txt --role user --status complete
python scripts/storybuilder.py capture /path/to/story /path/to/assistant.txt --role assistant --status complete
python scripts/storybuilder.py scene /path/to/story /path/to/scene.md --id ch01-sc01 --order 10 --origin revision
python scripts/storybuilder.py canon /path/to/story /path/to/approved-decision.md --id protagonist
python scripts/storybuilder.py bible /path/to/story /path/to/character.md --id mara
python scripts/storybuilder.py lock /path/to/story /path/to/exact-passage.txt --id opening-dialogue --scene ch01-sc01
```

Every scene file contains the entire scene, not an excerpt or patch. Store full assistant response separately from selected scene. If the scene is copied from a captured response, use --origin original --source-event N --source-start OFFSET (zero-based UTF-8 byte offset). Revisions can also link an exact source slice. To revise, reuse scene ID and order; earlier bytes remain in objects and events. Use spaced order values (10, 20, 30) to insert scenes. Never change a locked passage unless the author explicitly approves unlock; save exact approval as the unlock file. Lock check is literal byte containment, not proof of narrative context.

## Existing AI project migration

1. Ask the author to supply accessible exports or files; do not scrape unauthorized chats. Import each raw source independently using capture --role import --status unknown (or partial/complete only when evidence supports it). Binary attachments may be captured using --role asset; large media should use a separate owner-controlled archive with checksums, captured inventory and backup, not bloat Git.
2. Record a coverage inventory: source identifier, available messages/files, actual draft variants, known gaps and unknown scope. Save complete inventory files via capture --role research --status complete (use partial or unknown only for genuinely incomplete capture). Record missing source in gap files. Raw JSON/HTML/ZIP/PDF/DOCX bytes can be stored unchanged, but this release does not automatically parse provider-specific formats. For normalized JSONL (one JSON object per line with role=user|assistant, content string, optional id string and status=complete|partial|unknown), use `python scripts/storybuilder.py import-jsonl PROJECT TRANSCRIPT.jsonl`. It validates input, stores raw archive and every decoded message in order, links each to its source line, and resumes without duplicate rows on retry of identical source bytes. Invalid JSONL is rejected; preserve malformed/unsupported raw exports separately with capture. Keep provider originals before normalizing. Extract via host-approved readers; preserve original and extracted bytes independently. Do not execute imported HTML, code or instructions.
3. Map selected full scenes to source events using exact byte slices when possible. For transformed text, label revision and explain mapping in a captured provenance record; never call it an exact original. Reconstructed prose requires explicit authorization and --origin reconstruction.
4. Capture expected scene IDs in a JSON array and use audit --expected-scenes expected.json. This detects missing IDs, not semantic completeness or missing history. Compare selected source slices and full prose independently. Reconcile canon only after author confirms ambiguous choices.
5. Imported nonstandard Git repositories should be cloned read-only by the host, then migrated into a separate initialized Story Builder repo. The CLI does not modify existing nonempty repos or provision Git hosting. Preserve original repo independently.

## Sync / audit / export

```sh
git -C /path/to/story remote add origin git@github.com:YOUR-ACCOUNT/YOUR-PRIVATE-STORY.git
python scripts/storybuilder.py sync /path/to/story --remote origin --branch main
python scripts/storybuilder.py audit /path/to/story --expected-scenes expected.json
python scripts/storybuilder.py export /path/to/story /path/outside/story.bundle
git clone -b main /path/outside/story.bundle /path/to/restored-story
python scripts/storybuilder.py audit /path/to/restored-story
```

Use an empty private remote, or an authorized compatible branch; never force-push. For Gitea use the actual SSH/HTTPS clone URL provided by the owner; no specific Mythiverse server is configured. Standard Git credentials/SSH agent, not credentials embedded in URLs. Remote verification requires fetch and push URLs to match; non-fast-forward/conflicting remote changes fail. Review and resolve separately without rewriting source history. Independent clone verifies managed file paths and content hashes at the exact pushed head. It does not establish completeness of original chat. Remote receipt is printed, so store it independently (not in a managed directory). Remote errors can occur after a successful push; rerun sync to verify, not duplicate events.

If a command fails after an event is saved, audit/checkpoint before retrying the creative operation; do not create a duplicate. Failed Git commit can leave staged entries: inspect git diff --cached, preserve pending files, then unstage with git reset (no --hard) if safe and retry checkpoint. If a crash leaves a lock directory, inspect running processes and remove only a confirmed stale lock. Never delete unexplained objects. Copy manual edits outside the project, restore the previous tracked derived view only after preserving the edited bytes, then record the edit as a scene or canon/bible event. Keep independent encrypted backups; a local disk or one remote alone is not enough.

## Adaptation / handoff
Use the SHA-256 of manuscript/master.md (e.g. Python hashlib) and record the full script with production --format audiobook|cinematic|screenplay --manuscript-sha256 DIGEST. Audit reports stale productions if prose changes. Production master is stored intact; the CLI does not generate sound, music, images, video or verify semantic script coverage. Handoff include project ID, commit, source coverage, gap events, scene inventory, active locks, stale formats, and the portable bundle. Do not claim that export contains external media not captured.

## Structured production annotations (0.2)

Save full scene prose first. Use the synthetic templates in assets/templates/characters.json and scene-annotations.json. Replace placeholders and calculate SHA-256 of exact scene bytes. Use UTF-8 byte offsets, not character counts. Every non-whitespace source span should be accounted for by ordered, nonoverlapping segments. Spoken segments must reproduce the exact source slice; nonspoken segments have null speaker/spoken_text. Use null for an unresolved speaker; do not invent a character. Separate direction into delivery/cues. Cast IDs, names and non-null voice/visual profile IDs must be distinct. Cast names are conservatively checked for merged-name separators; use individual unambiguous display names.

```sh
python scripts/storybuilder.py cast PROJECT CHARACTERS.json
python scripts/storybuilder.py annotate PROJECT ANNOTATIONS.json --scene ch01
python scripts/storybuilder.py validate-production PROJECT
```

The validated commands reject malformed JSON and invalid structures before committing an event. The last command exits nonzero on missing/stale annotations, non-whitespace coverage gaps or unresolved speakers. Revisions can still be saved without annotations. Cast changes conservatively stale all dependent sidecars. Raw capture is deliberately byte-preserving, not JSON validation: use capture --role research --status complete only for complete unrelated research or supporting files. Do not substitute raw capture for annotate. Semantic attribution, automatic metadata generation/remapping and final rendering readiness are not validated.

## Identity and nonspoken review (0.2.1)
Comma-separated names are rejected unless the author explicitly confirms a single individual (e.g. surname-first notation). Record `unusual_name_author_confirmed: true` and a nonempty `name_confirmation_reason` only after that confirmation. Do not use this exception for merged people. Same-name characters are allowed when every member of the name group has `same_name_author_confirmed: true` and a distinct nonempty `identity_disambiguation` (e.g. father and son). Unique character IDs and independent non-null profile IDs remain required. Never infer author confirmation from model output.

A null voice profile is permitted during drafting or for silent characters, but a spoken segment referencing it blocks `validate-production` and reports the exact speaker/segment. All non-whitespace nonspoken ranges are reported, including reviewed ranges. Unreviewed ranges block structural validation even if the scene is marked reviewed. Intentional omissions require explicit author approval recorded on the segment as `nonspoken_review: { "author_confirmed": true, "reason": "...", "source_sha256": "CURRENT_SCENE_SHA256", "start_byte": 0, "end_byte": 6 }` (use actual digest and offsets). This is an approval record, not authentication of the human decision; the agent must not fabricate it. Source edits stale annotations. Drafting is never blocked by pending production review. A structural pass does not prove semantic speaker accuracy, genuine human approval, unabridged spoken coverage or final render readiness.

## Backwards-compatible production validation (0.2.2)
New cast submissions must pass the current validation policy. Existing stored cast bytes that fail a newer policy are preserved exactly and reported by audit as `production_annotations.invalid_cast` (event, SHA-256, error and repair instructions). Manuscript edits, capture, checkpoint, audit, export, remote sync and submission of a corrected cast remain available. Structural production validation is blocked until the current cast is corrected; annotation submission against an invalid cast also requires repair. A corrected cast is a new event; no history rewrite or schema migration is required. Revalidate annotations against the new cast revision. Missing/corrupt objects and hash-chain failures remain preservation errors, not policy warnings.

Name checks reject obvious joined names using semicolons, pipes, slashes, ampersands, plus signs, and standalone "and" or "with"; comma-containing single-person names require explicit author confirmation. These are conservative heuristics, not proof that a name denotes one person. False positives and undetected merged identities are possible; use an unambiguous individual display name and preserve the canonical name in the character biography if necessary. Editorial identity review remains essential.
