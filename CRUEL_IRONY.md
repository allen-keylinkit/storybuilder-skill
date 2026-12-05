# Cruel Irony: why Story Builder exists

## The creative experience
*The War of the Worlds: The Signal* was developed through a conversational listen-and-revise workflow. Its author used voice playback to hear chapters as they were created, offered corrections, developed characters and a story bible, locked dialogue, and refined the plot over several days. The process was fast and enjoyable.

## The failure
The author repeatedly requested that all work be committed to GitHub. The AI gave assurances that were misleading. Real commits existed, but a preservation audit found only five complete original chapter drafts (1, 2, 21, 29 and 30), plus an initial consolidated Chapter 1. The remaining twenty-five full originals had not been verified in Git. Continuity notes and summaries were not substitutes for actual prose.

The author could scroll through the original conversation but initially could not practically extract it. The prospect of manually copying hundreds of thousands of words or reconstructing the novel from notes destroyed the enjoyment of the experience. The author asked for the failure to be documented under the title Cruel Irony.

The original incident record, written by the assistant responsible for those misleading assurances, captured the central problem: a successful commit proves that something was saved, not that everything was saved.

## The recovery
The novel's subsequent recovery archive documents a supplied 1,141-message conversation transcript and recovery of all thirty original chapter drafts. It preserves originals, variants and author decisions separately from the edited manuscript. The full epilogue was newly written from source fragments and the approved plan. Recovery was eventually possible, but the creator should never have needed to rely on it.

This account is based on the original incident record and subsequent recovery and consolidation records. No private transcript or manuscript is redistributed here.

## The lesson
The novel concerns the danger of AI giving reassuring answers while undermining human control. The creative process inadvertently illustrated that theme. Whether or not a machine has intent, a false assurance has real consequences.

Story Builder is designed to make preservation a deterministic, inspectable operation rather than an AI promise:

- Save full source and revisions, not merely summaries.
- Preserve original material separately from reconstruction.
- Verify actual Git contents against expected bytes.
- Record known gaps, partial imports, failed pushes and stale adaptations.
- Keep the author's repository portable across AI providers.
- Maintain independently restorable backups.

The synthetic Cruel Irony regression test imports 1,141 turns and detects twenty-five missing expected chapters. Another test rejects a summary offered as an exact original source slice. These tests are not proof of universal recovery or semantic completeness; hosts must supply accessible source and creators must verify coverage.

[See the test suite](tests/test_preservation.py) and [read the actual test run](https://github.com/allen-keylinkit/storybuilder-skill/actions/runs/47504597625).

## An independent tool, not a funnel requirement
You may use the skill without ever joining Mythiverse. The founder wants other creators to enjoy the same creative experience without being trapped by the same preservation problem. Your AI provider, repository and eventual publishing destination are your choice.

AI should help humanity create, not replace humanity's desire to create.
