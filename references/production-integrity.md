# Production Integrity Standard — invisible annotation and progressive enrichment

## Author experience (skill guidance)
Creative prose and listen-and-revise playback are the primary interface. Never force the author to fill production forms or approve every cue during drafting. Write the full readable scene first; preserve exact available text immediately. Capture lightweight production metadata as part of the same creative operation where supported, or in an explicitly separate enrichment pass. Never send markup, IDs, stage directions or hidden metadata to ordinary narration playback. Do not claim asynchronous enrichment is running unless the actual host supports and executes a durable job. No credit consumption or external media generation without applicable authorization.

## Three levels of enrichment
L0 (capture, required): full source bytes, revision ID/hash, scene and segment IDs, ordering, speaker/narrator identity if known, spoken versus nonspoken text, explicit author directions, source event/range and uncertainty. Preserve exact text even if metadata fails. Missing attribution remains unresolved, never guessed as approved.
L1 (draft annotation, best effort during creation): location/time, POV, character presence and appearance states, voice delivery/inflection/emotion, speech channel, acoustic space/reverb intent, ambience, sound effects, music motif/silence and narrative cue anchors. Use existing canon IDs. Inherit stable context at scene level; override only changes at segment/shot level. Distinguish explicit direction, inferred proposal, inherited default, unresolved and approved. No invented approved canon.
L2 (production pass, opt-in): review every unresolved attribution, expand shot lists, performance direction, asset references, pronunciation, effects, music, ambience, rights, actual clip timing and mixes. Generate human-readable mega script and machine-readable production data from the same versioned source. No final render until applicable blockers pass. Plain manuscript-only users need not complete L2.

## Invisible does not mean secret
Use transparent inspectable sidecar metadata, not invisible Unicode, HTML comments in prose, or private model reasoning. Provide optional metadata inspector; author can correct it and export all records. Use stable segment IDs plus revision-bound UTF-8 byte ranges and exact source digest. Never attach metadata solely to paragraph number or a fragile global character offset. Retain original prose and earlier metadata versions. Track author direction separately from inferred creative cues.

## Revisions
On scene edit, preserve full prior and new source, carry forward stable IDs for unchanged spans using a deterministic diff, invalidate or remap changed spans explicitly, create IDs for insertions/splits/merges, retain lineage. Revalidate speaker, location, character state, cue anchors and dependency graph. Do not silently shift cues to wrong lines. Context changes invalidate affected inherited tags even if text unchanged. Preserve old production masters and approved media. Mark stale dependencies, do not automatically regenerate costly assets. If enrichment is interrupted, durable source is already preserved and pending status is visible.

## Production data model
Narrative scene -> ordered performance segments -> optional visual sequences/shots; separate timed audio/music/ambience/SFX tracks. Every individual character, important recurring object, location, vehicle, animal, AI source, theme and reusable sound has a unique ID. Separate identity from state, voice from performance, role from performer, source from delivery channel. One speaker per segment; overlap is separate segments. Narration, dialogue tags, internal thought, written/readback text and nonverbal events have explicit types. Each segment references exact source spans or authorized adaptation. Scene defaults include location, date/time, POV, present character IDs and states, acoustic space, ambience, score/silence. Cues have stable anchors and start/stop/transition intent; do not restart inherited ambience/music at every paragraph. Numeric timing estimates are provisional; actual approved recordings drive final sync.

## Production integrity gates
1. Unique identities, separate visual and voice profiles, no merged cast rows; minor/silent characters registered as applicable.
2. Exact source coverage, order, locked text and authorized adaptation mapping; one speaker per spoken segment; no crew directions in TTS input. Ambiguity blocks final rendering, not drafting.
3. Physical world bible, location geometry, object/wardrobe/character states, chronology and world/character/audience knowledge boundaries.
4. Shared pronunciation dictionary; consistent base voice and provider-specific settings; emotion, pace, channel and reverb independently represented.
5. Narrative scenes separate from shots; shot-level character/asset/state references, visual continuity and no premature revelations.
6. Actual audio durations drive final cinematic timeline; keep clean independent speech, music, ambience, SFX and effects stems; preserve intentional silence and theme IDs.
7. Asset manifest: model/version, prompt, negative prompt where supported, seed where supported, settings, inputs and hashes, output checksum, consent/license, source revision, status. Preserve actual approved files; reproducibility not guaranteed.
8. Dependency graph and invalidation; changed source/canon/voice/appearance affects only relevant outputs. Stale outputs not eligible for final release. No hidden regeneration or surprise charges.
9. Distinguish planned, specified, generated, reviewed, approved, preserved and rendered states using actual evidence. A prompt is not an asset. A script is not a rendered audiobook.
10. Human-readable and machine-readable masters derive from one versioned production record. Validate references, full performance coverage, assets, rights, captions, release provenance and independent restore. Editorial/artistic accuracy still requires review.

## Skill-only implementation boundary

The CLI now validates structured records with `cast PROJECT CHARACTERS.json`, `annotate PROJECT ANNOTATIONS.json --scene SCENE_ID`, and `validate-production PROJECT`. Save prose first. Invalid structured JSON, merged names, duplicate IDs/profiles, unknown speakers, invalid anchors and mismatched source or spoken text are rejected before the annotation event is committed. Incomplete coverage, unresolved speakers and stale scene/cast hashes appear in audit and block the structural validation command; they do not block ordinary manuscript drafting. Valid annotations are distinct events, not uncertain conversation captures. See the templates and workflows. For unrelated complete research files use `capture --role research --status complete`; this raw archive command intentionally accepts arbitrary bytes and does not certify JSON validity. Never use raw capture as a substitute for validated production metadata.

Automatic tagging, deterministic remapping, semantic speaker identification, asset/rights verification, full mega-script compilation and final rendering gates are not implemented. The broader requirements above are creative guidance and future acceptance criteria, not claims of code enforcement. Structural pass is not final render readiness. The agent can infer sidecars in a separate pass; no background processing claim without a real job. Never modify prose to embed metadata. No change to any existing novel repository.

## Acceptance scenarios for implementation
- Long chapter readback contains prose only, no markup, and exact source is preserved even if enrichment fails.
- Two characters in one paragraph become separate speaker segments; narrator tag remains narrator. Unknown speaker flagged, not merged.
- A location transition changes inherited room tone/reverb and stops or crossfades the previous ambience once, not at each paragraph.
- Author specifies silence and a whispered line; explicit direction survives revisions and overrides inferred score.
- Insert/delete/move paragraphs; unchanged IDs retain lineage, changed anchors become stale, no wrong-line cues.
- Change a character appearance; voice assets remain valid where independent; affected shots stale. Change voice; affected audio/mix/timing stale.
- Reveal a secret only at authorized narrative point; earlier images and dialogue cannot knowingly expose it.
- User stops at manuscript; no mandatory final casting, image creation, timing or production spending.
- Later enable audiobook/cinematic mode; use captured metadata, review unresolved fields, preserve exact source and generate complete masters.
- Detect missing media despite complete prompts, duplicate speaker IDs, unresolved assets, invalid anchors, stale source hash, unauthorized spoken changes and missing source coverage.
- Restore source, metadata and assets independently of original AI host. Test with synthetic projects only.

## Identity and nonspoken review (0.2.1)
Comma-separated names are rejected unless the author explicitly confirms a single individual (e.g. surname-first notation). Record `unusual_name_author_confirmed: true` and a nonempty `name_confirmation_reason` only after that confirmation. Do not use this exception for merged people. Same-name characters are allowed when every member of the name group has `same_name_author_confirmed: true` and a distinct nonempty `identity_disambiguation` (e.g. father and son). Unique character IDs and independent non-null profile IDs remain required. Never infer author confirmation from model output.

A null voice profile is permitted during drafting or for silent characters, but a spoken segment referencing it blocks `validate-production` and reports the exact speaker/segment. All non-whitespace nonspoken ranges are reported, including reviewed ranges. Unreviewed ranges block structural validation even if the scene is marked reviewed. Intentional omissions require explicit author approval recorded on the segment as `nonspoken_review: { "author_confirmed": true, "reason": "...", "source_sha256": "CURRENT_SCENE_SHA256", "start_byte": 0, "end_byte": 6 }` (use actual digest and offsets). This is an approval record, not authentication of the human decision; the agent must not fabricate it. Source edits stale annotations. Drafting is never blocked by pending production review. A structural pass does not prove semantic speaker accuracy, genuine human approval, unabridged spoken coverage or final render readiness.
