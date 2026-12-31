# Prompt for the coordinator: helpers for the baking (31 December 2026)

```text
New job for you, on my word: get helpers for the final light (baking) of my approved buildings.

Repository Ghilborn/Idle_realm, branch world3d. Fetch it first, then read docs/plans/world_rebuild/BAKING.md from top to bottom. It holds everything: start, claiming, baking, waiting, looking, where the final files are saved, marking done, and what to do when something goes wrong. The list is stage 6 of the task board: one task for each building.

This changes one earlier rule: until now you were to stay away from the building agent's work. Baking tasks of stage 6 may now be given to helpers. Everything else about the buildings stays mine and the building agent's: no changes to shapes, furniture, colours or lamps.

How to do it:
1. Every helper needs a machine of its own (its own cloud session). Several helpers on one machine do not help: only one bake runs at a time on a machine. Nobody bakes on my PC except the building agent, who works through the same list there under the name "buildings". Leave its claims alone.
2. Start ONE helper first. Only when its first building is baked, looked at, pushed and marked done, start the others, seven at most. The cloud has not been tried with this tool yet.
3. A smaller, cheaper model is enough for the helpers. The work is a handful of commands and looking at pictures.
4. Give each helper the prompt below with a name of its own (bake-1, bake-2, ...).
5. Zero-token waiting, for the helpers and for you: nobody polls. A batch of bakes is started in the background and ends by itself when it is finished or when something fails; the helper ends its turn and is woken by that. If a machine cannot wake its helper, it uses the one silent wait command from BAKING.md, part 4. You look at the board when a helper reports, not in between.
6. A blocked building: collect them and tell me in one message. The building agent repairs them.
7. Watch my usage. At 98% of the week, let the helpers finish what is baked, release the rest, and stop.
8. Tell me only: when the first helper has proved that it works and how many minutes a building takes there, when something is blocked, and when all are done.

Prompt for each helper:
"You bake finished buildings for my game Idle Realm. Your name is bake-1. Repository Ghilborn/Idle_realm, branch world3d. Read docs/plans/world_rebuild/BAKING.md once, and nothing else. Set up as in part 2 (cloud). Then repeat: start 'python tools/world3d/bake.py batch --as bake-1 --count 4' as a background command and end your turn without polling; when it ends, look at the picture of each building beside the approved one, and run 'python tools/world3d/bake.py finish <tasks> --looked "what you saw"'. Go on until it says NOTHING BAKED. Change nothing about how a building looks. If something is wrong, use part 6; after three tries, block the task and take the next one. Push only to world3d, never to main, never by force, no pull requests. No names, mail addresses or personal paths in commits or notes. Before you stop: finish what is baked and release what is not. Report at the end in a few lines: which buildings are done, minutes for each, what is blocked and why."
```
