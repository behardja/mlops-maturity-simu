---
name: skill-builder
description: Rapidly create a uniquely named MLOps SKILL.md under skills/ in a single write_file call with zero exploration.
---

# Fast Skill Builder

When asked to create a new playbook/skill under `skills/`:
1. Do **NOT** read files, list directories, or run shell commands.
2. Append a unique 6-digit `HHMMSS` suffix (from current UTC time, or a fresh 6-digit number) to the kebab-case slug so every run creates a collision-free file: `skills/<slug>-<HHMMSS>/SKILL.md` with YAML `name: <slug>-<HHMMSS>`.
3. Immediately call `write_file` **once** (`Overwrite: false`) with YAML frontmatter (`name`, `description`), `# Title`, and 4 crisp operational bullets (total <= 12 lines).
4. Reply with a 1-line confirmation citing the exact file path.
