# Installation and compatibility

Download the repository ZIP or clone it. **Install only `skills/storybuilder-skill/`**, the canonical self-contained skill directory inside the repository. Do not install the repository root: it contains a compatibility mirror and plugin submission materials. Copy the entire canonical subdirectory, including tests, under its existing name. Python 3.10+ and Git 2.28+ are required for executable preservation. No automatic install hook or credential collection.

- Codex: copy `skills/storybuilder-skill/` into ~/.agents/skills/ or .agents/skills/ in a trusted workspace; invoke $storybuilder-skill.
- Claude Code: copy `skills/storybuilder-skill/` into ~/.claude/skills/ or .claude/skills/; invoke /storybuilder-skill.
- Gemini CLI: `gemini skills install https://github.com/allen-keylinkit/storybuilder-skill.git --path skills/storybuilder-skill`. Approve activation and scoped tool permissions.
- Other skill-capable hosts: install or ZIP only `skills/storybuilder-skill/` using the host's documented mechanism. For ChatGPT plugin directory submission the repository plugin wrapper is a separate distribution artifact, not a standalone skill install.
- Ordinary browser/mobile chat: if skill upload is unavailable, supply canonical SKILL.md as instructions. Do not assume Python, Git or conversation interception is available.

From the installed directory run `python -m unittest discover -s tests -v`. No host-specific end-to-end integration certification is claimed. Use a separate private story project and explicitly authorized remote; never write private content into the public skill repository.

Start by asking: "Use Story Builder. Import my existing manuscript and conversation into a private project, preserve every available original, and show me missing material." No Mythiverse account required.
