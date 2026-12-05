# Story Builder Skill

Portable AI-assisted writing and project preservation for Mythiverse. Release 0.1.0.

**AI helps you create; your story remains yours.** Start with an idea, import existing work, listen and revise, develop canon and a story bible, prepare a manuscript, audiobook, cinematic audiobook or screenplay, and move between compatible AI hosts.

Install the entire repository as a skill folder named `storybuilder-skill` (not SKILL.md alone). See SKILL.md and references/install.md. Python 3.10+ and Git 2.28+ are required for executable preservation; no Python packages, AI API keys or Mythiverse account are required.

## Important
This is a public skill repository, not a place to store your private story. Initialize a separate local project and use a private GitHub, Gitea or other Git remote you control. Remote writes require your authorization. Do not commit secrets. Do not paste private exports into this repository.

The CLI preserves supplied bytes, records append-only events, compiles selected scene revisions, validates locked passages, commits and verifies an independently fetched remote snapshot. It supports resumable import of normalized JSONL transcripts, including exact decoded message text and raw archive bytes. It cannot intercept closed AI chat sessions, identify every missing historical message or prove that supplied text is the entire original. Host integration, expressive playback, managed Gitea hosting, web sync and paid production are separate capabilities, not bundled services.

## Start
```sh
python scripts/storybuilder.py init /path/to/my-story --title "My Story"
python scripts/storybuilder.py import-jsonl /path/to/my-story /path/to/normalized-transcript.jsonl
python scripts/storybuilder.py --help
python -m unittest discover -s tests -v
```

Tell your AI: "Use Story Builder. Start a new story" or "Use Story Builder to import my existing manuscript and AI conversation into my private repository." Read references/workflows.md for exact CLI examples.

Inspired by the creation of The War of the Worlds: The Signal: a fast, conversational listen-and-revise process and a preservation failure that made independent verification essential.

License: no redistribution or commercial license is asserted here; the repository owner may choose a license. Public availability is not a grant of rights to third-party content.
