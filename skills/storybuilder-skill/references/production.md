# Production masters

Keep original manuscript intact. Each full master references the precise SHA-256 of manuscript/master.md and stable scene IDs. Record via production command. Script generation is the agent's work; the CLI stores exact bytes and flags stale adaptations. Do not claim rendered media.

## Manuscript
The master is the complete selected prose. Preserve chapter headings, dialogue, front/back matter and intentional scene breaks. Never compress prose to fit a context window. Work scene by scene with the full relevant original.

## Audiobook
Unabridged by default unless explicitly authorized. Include narrator and speaker IDs, exact spoken text, pronunciation guide (IPA or readable cue), voice/casting descriptions, emotion, pacing, pauses, transitions, alternate takes and timestamps or estimated duration. Distinguish stage directions from spoken words. Include every source paragraph or explicit mapping for authorized adaptation. Review source-to-script coverage scene by scene. Estimated timings are not rendered timings. Consent and license for any cloned voice.

## Cinematic audiobook
All audiobook fields plus ambience, sound effect cue, music cue, silence, reverb/space, ducking, fades, visual descriptions, reference assets, shot composition, duration, transitions, captions, visual consistency, safe rights/consent records, production notes. Maintain a separate cue sheet and asset inventory if desired; capture both. Map every spoken passage to manuscript or approved adaptation. Make direction readable by a human director and structured for future render jobs. Distinguish original score direction from licensed recordings; never assume existing music is cleared. Final mix/export requires actual rendering tools.

## Screenplay
Adaptation by explicit author choice: scene heading (INT/EXT, location, time), action, character name/dialogue, parentheticals where helpful, transitions, source scene mapping, changes and author approvals. Do not pretend a novel is a shooting script; production design, budgets and shots are separate. Preserve alternate endings and source versions.

## Per-scene template
Scene ID / manuscript digest / source paragraph IDs or exact offsets / speaker / exact spoken lines / delivery / timing / SFX / music / space / visuals / rights / approval / status. Keep production artifacts independently versioned. If prose changes, audit reports stale master; re-review and regenerate only affected cues where possible. Keep prior master and media. Record coverage and rights review as captured files. Publishing requires explicit release selection and audience visibility, not Git sync.

## Character identity and asset isolation (creative guidance)

- One distinct person or fictional speaking source per stable character ID, cast row and character bible record. Never combine spouses, twins, siblings, clinical teams, reporters, or unrelated supporting characters into a shared identity or a slash-separated cast row. Relationships and scene membership are links between IDs, not identities.
- Every identifiable on-screen character (including silent characters) receives a separate visual profile, individual reference images and versioned appearance states. Each speaking character receives an independent voice profile, voice assignment and dialogue attribution. Missing appearance or voice details are marked pending, not invented as approved canon. A single actor may perform multiple parts only with explicitly approved distinct character-specific performance profiles.
- One speaker ID per spoken segment. Narration, younger/older performances, radio/recorded versions and other tracks of the same individual are variants of that identity, not a second person. Overlapping dialogue is separate timed segments. Anonymous roles are given stable individual IDs scoped to the actual person, not reused indiscriminately across scenes; ambiguous attribution blocks final rendering until reviewed. Groups may appear in shot lists as arrays of distinct IDs, never as an individual asset target.
- Each visual cue resolves character IDs to the correct individual reference asset and appearance state; each voice cue resolves speaker ID to the correct voice profile and track. Do not generate a composite portrait or shared voice from a grouped biography. A group scene may intentionally show several people together using their separate references.
- Audit the full manuscript, cast, bible, dialogue labels and scene appearances, including minor and silent roles. Detect combined cast rows, duplicate IDs, ambiguous names, missing references and unresolved assignments; block final production on unresolved identity/asset errors. Preserve source prose, and regenerate affected exports after correction. Do not claim semantic attribution is verified by a simple string check.

Regression example (synthetic): Mara (engineer), Felix (teacher and Mara’s spouse), and an unnamed neighbor are three independent identities, never "MARA / FELIX / NEIGHBOR". Relationships do not justify a shared voice or image.

Use `cast`, `annotate` and `validate-production` for supported structural checks; see production-integrity.md. Artistic, semantic and final render checks remain editorial guidance.
