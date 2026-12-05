# Installation and compatibility

Download the repository ZIP from GitHub or clone it. Extract/copy the entire skill directory under the name storybuilder-skill. Inspect scripts and run tests before granting filesystem/network access. Dependencies: Python 3.10+ and Git 2.28+; use a supported terminal. No automatic install hook, hidden network request or provider credential collection.

Codex: use its skill installer for the repository or place the folder under ~/.agents/skills/storybuilder-skill (user scope) or .agents/skills/storybuilder-skill (project scope). Restart if not detected; invoke $storybuilder-skill. See https://learn.chatgpt.com/docs/build-skills and https://github.com/agentskills/agentskills/blob/main/docs/specification.mdx .

Claude Code and other Agent Skills-compatible hosts: use the host's documented skill directory/installer; copy the whole directory, not just SKILL.md. Check current host requirements and tool permissions. No claim of tested integration with every host.

ChatGPT Work or other hosts with skill import: upload/enable the skill using the supported UI if available; verify access to local execution and the repository. Ordinary chats can read instructions but cannot enforce file writes or intercept all turns. If unavailable, run CLI separately or use a capable agent. An installed skill does not automatically grant Git or network permissions.

Start by asking "Use Story Builder. Import my existing manuscript and conversation into a private project, preserve every available original, and show me missing material." Choose a local directory and authorized Git remote. Managed Mythiverse Gitea and repository-connect workflows are future services; the current skill works with any compatible remote you configure. Never commit private stories into the public skill repository.
