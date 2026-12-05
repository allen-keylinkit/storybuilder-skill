# Cross-platform Story Builder

One Agent Skills-compatible core, one Python/Git project format. No provider-specific API dependency. The OpenAI plugin manifest is a distribution wrapper, not a dependency of the skill.

## Gemini CLI
Install the canonical skill subdirectory:
```sh
gemini skills install https://github.com/allen-keylinkit/storybuilder-skill.git --path skills/storybuilder-skill
```
Use /skills list and /skills reload; approve activation and scoped tool permissions. Reference: https://geminicli.com/docs/cli/skills/

## Claude Code
Clone the repository to a temporary directory, then copy the entire skills/storybuilder-skill directory into ~/.claude/skills/ (or .claude/skills/ in a trusted project). Use /storybuilder-skill or ask Claude to use Story Builder. Reference: https://code.claude.com/docs/en/skills

## Codex
Copy `skills/storybuilder-skill/` into ~/.agents/skills/ or the workspace .agents/skills/ directory. Invoke $storybuilder-skill. ChatGPT plugin submission is a separate packaging and review process.

## Browser and mobile chat
Where custom skill upload is supported, package only `skills/storybuilder-skill/` with its SKILL.md, scripts, references and assets. Otherwise supply the skill instructions as context. Do not assume Gemini Gems, Claude chat or ChatGPT mobile can execute Python, access Git credentials, intercept conversations or push to a repository. Use a compatible agent/terminal or future authorized Mythiverse connector for those operations.

## Interoperability
Use a separate private story repository, Python 3.10+, Git 2.28+, explicit authorization and normal host permission prompts. Before changing hosts, checkpoint, sync and verify, then clone or open the same project and audit it. Preserve IDs, source events, locked passages and adaptation lineage. Never upload private material to the public skill repository.

## Release gates
Run `python -m unittest discover -s tests -v` from `skills/storybuilder-skill/`; CI compares the compatibility mirror and tests the installed copy. Then test discovery, activation, permissions, local checkpoint, remote verification, bundle restoration and a cross-host handoff in Claude Code, Gemini CLI and Codex. Test consumer web/mobile upload separately where available. No host-specific end-to-end tests have been performed yet. Directory approval on one provider does not imply approval on another.
