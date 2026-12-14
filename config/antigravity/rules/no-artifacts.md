---
trigger: always_on
description: "Disable Antigravity artifacts for terminal/SSH workflows; respond inline instead."
---

# No Artifacts (Terminal Workflow)

- Never create, edit, or update Antigravity artifacts (never set `ArtifactMetadata` and never write reports, plans, or checklists into `<appDataDir>/brain/<conversation-id>/`).
- Always present plans, reports, checklists, and summaries directly inline in the terminal response, or write normal files inside the active project workspace when asked.
- Scratch files under `<appDataDir>/brain/<conversation-id>/scratch/` are still allowed only for temporary scripts, intermediate data, or generated images when needed.
