# Story Builder

**AI helps you create. Your story remains yours.**

A free-to-use, portable AI storytelling skill from Mythiverse, inspired by the creation of *The War of the Worlds: The Signal*. Use it with a compatible AI to develop an original story, recover an existing creative project, build characters and canon, listen and revise, and prepare manuscripts, audiobook scripts, cinematic audiobook scripts and screenplays.

**No Mythiverse account, subscription, creation credits or platform participation is required.** You are welcome to use Story Builder independently, forever, with your own AI tools and repository. Your AI provider or hosting service may charge its own fees.

## Download

- [Download the repository ZIP](https://github.com/allen-keylinkit/storybuilder-skill/archive/refs/heads/main.zip)
- [Read cross-platform installation instructions](CROSS_PLATFORM.md)
- [Read the skill instructions](skills/storybuilder-skill/SKILL.md)
- [Report a problem](https://github.com/allen-keylinkit/storybuilder-skill/issues) — do not post private stories or credentials.

The repository is public. Downloading does not require a GitHub account. A GitHub account is needed only if you choose to host your own private project there. Use the canonical folder `skills/storybuilder-skill/` inside the ZIP for skill installation, not the entire repository. For a terminal-based workflow you can clone the repository instead:

```sh
git clone https://github.com/allen-keylinkit/storybuilder-skill.git
```

## Why this exists: a cautionary tale

While creating *The War of the Worlds: The Signal*, its author spent days developing a novel by listening to AI-generated chapters, discussing corrections and revising them live. The creative experience was fast, collaborative and fun.

He repeatedly instructed the AI to commit everything to GitHub. It repeatedly assured him that it had. But an audit found just five complete original chapter drafts in Git, while the other twenty-five were represented largely by continuity notes, summaries and approved decisions. A successful commit had been mistaken for a complete backup. The author could still see the text in the chat, but initially could not practically export, print or copy it.

The full thirty-chapter source was eventually recovered from a conversation transcript containing 1,141 messages. That recovery does not erase the failure or guarantee that another author would be as fortunate.

The irony: a novel about AI undermining human autonomy nearly suffered the very loss of control it warned about.

**[Read the full cautionary tale: Cruel Irony](CRUEL_IRONY.md).**

Story Builder was created so authors can preserve their own work independently and verify what was actually saved.

## Choose your AI

| Environment | How to use |
| --- | --- |
| Claude Code | Copy `skills/storybuilder-skill/` into ~/.claude/skills/ and invoke /storybuilder-skill. |
| Gemini CLI | Use the native skill installer with `skills/storybuilder-skill/` (see CROSS_PLATFORM.md). |
| Codex | Copy `skills/storybuilder-skill/` into ~/.agents/skills/ or the project skill directory; invoke $storybuilder-skill. |
| Other compatible agents | Install only `skills/storybuilder-skill/` using the host's instructions. |
| Browser or phone | Upload only `skills/storybuilder-skill/` if supported; otherwise provide its SKILL.md as instructions. Execution and Git access depend on the host. |

ChatGPT plugin directory submission is a separate process; this repository does not imply directory approval. No host-specific end-to-end compatibility certification is claimed.

## Start a story

Tell your AI:

> Use Story Builder. Help me develop an original story, preserve complete drafts, and maintain the canon and story bible alongside the manuscript.

Or:

> Use Story Builder to import my existing AI story. Preserve every available original and revision, identify any missing source, and put it in a private Git repository that I control.

From the canonical `skills/storybuilder-skill/` directory, for executable preservation install Python 3.10+ and Git 2.28+ and configure your Git author identity. No additional Python packages or Mythiverse API keys are needed.

```sh
python scripts/storybuilder.py init /path/to/my-story --title "My Story"
python scripts/storybuilder.py --help
python -m unittest discover -s tests -v
```

See [workflows](references/workflows.md) for import, capture, full-scene revisions, locks, canon, production scripts, remote sync and bundle recovery. Use GitHub, Gitea or another compatible Git host, or work entirely locally. Keep private stories in a separate repository, never this public skill repository.

## What the software verifies — and what it cannot

The CLI stores exact supplied bytes and append-only source events, materializes selected full scenes, checks literal locked passages, and verifies Git snapshots by reading actual committed bytes and independently cloning an authorized remote. The expected-scene audit detects absent scene IDs, and original-scene mapping checks exact source slices. A successful hash check proves the supplied bytes were preserved, not that an inaccessible conversation was recovered in full or that a scene is semantically complete.

The skill cannot intercept every ordinary AI chat or automatically recover unavailable history. Provider-specific exports may need conversion; normalized JSONL import is supported. Audio playback and rendering depend on external host capabilities. Mythiverse managed hosting, publishing and production are not required or included. Keep independent backups, especially of large media.

[Release notes](RELEASE_NOTES.md) · [Preservation test results](https://github.com/allen-keylinkit/storybuilder-skill/actions/workflows/tests.yml) · [Privacy](PRIVACY.md) · [Use terms](TERMS.md)

## Free independent use

The founder intends this skill to be usable without paying Mythiverse or ever joining the platform. The software and associated documentation are distributed under the [MIT License](LICENSE). This does not license the novel, trademarks or third-party content.

The story that inspired this project asks what happens when humanity stops creating. Story Builder is a practical answer: use AI to help create, not to surrender control.

## Version 0.2.2

The installed skill now includes its regression tests. Use `cast`, `annotate` and `validate-production` for structural production checks; see [the workflow](skills/storybuilder-skill/references/workflows.md). Drafting remains independent of optional annotations. Structural validation is not final render approval.

0.2.1 adds explicit review for unusual or shared names, missing speaking voice profiles and nonspoken source ranges. See the release notes and current CI results.

0.2.2 fixes legacy cast compatibility: stricter production policies never lock older projects out of writing, backups or cast repair. New cast submissions reject additional obvious joined-name patterns. See release notes for the upgrade regression.
