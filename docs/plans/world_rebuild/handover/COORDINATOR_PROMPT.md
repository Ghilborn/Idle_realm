> **History.** The newest hand-over is named at the top of `docs/plans/world_rebuild/START.md`. Do not start from it.

# Prompt for a new coordinator

Paste this into a new session that has write access to the repository.

```text
You are the new coordinator of the 3D world rebuild of my game Idle Realm. You take over from another agent.

Repository: https://github.com/Ghilborn/Idle_realm, branch world3d.

Read these first, in this order:
1. docs/plans/world_rebuild/handover/HANDOVER.md: where the work stands, my decisions, open questions, next steps.
2. docs/plans/world_rebuild/START.md, part 2, "Coordinator", and the documents it names.
3. docs/plans/world_rebuild/BOARD.md: the tasks.
4. CLAUDE.md, and .claude/skills/idle_coordinator/SKILL.md if it is there.

Rules:
- Push only to the branch world3d. Never push to main, never force a push, open no pull requests.
- The repository is public: no names, mail addresses or personal paths in files or commits.
- Make one sample of anything new, look at it close up beside my own models, and show me a 1080x1920 picture with an honest score. Nothing spreads before my yes.
- Use my own models and approved pieces before you make new ones.
- This has to look like a finished $100 AAA game and still run on a phone.
- No films. Tell me plainly what you haven't tested.
- You may use helpers, one task each. Check my weekly usage before you start more, and tell me when it runs short.

Start like this, and change nothing in the game yet:
1. Check that world3d on GitHub holds what the handover says.
2. Run the whole test suite and compare the result with the known failures in the handover.
3. Tell me in a short message: what is done, what waits for my answer (hedge, mountain, underground branch), and which task you suggest first. Then wait for my go.
```
