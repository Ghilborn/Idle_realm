# World rebuild: start here

Idle Realm's world is being rebuilt from flat 2D pictures into real 3D buildings and landscapes with film-like light. The hero, the quests, the saves and the rules of the game stay. This page tells you which document to open, and when. **Do not read everything:** together the documents are over 60,000 tokens, and most tasks need a small part.

**New coordinator:** read `handover/2027-01-02/HANDOVER.md` first. **It is the newest; this line is the only place that says so.** It holds where everything stands, every open item, the known faults and the order of the last steps. How the baked buildings work stands in part 4 of `handover/2027-01-01/HANDOVER.md`. The owner's newest words: `handover/2027-01-01/OWNER_ANSWERS.md`. The older folders are history: open one only when a document names it for a detail. The prompt that starts a new coordinator: `handover/2027-01-02/COORDINATOR_PROMPT.md`.

**Before anything else:** a stage may only be worked on after the owner has said yes to it. The yes stands as a row in `GUIDE.md` section 1, or the owner gives it to you in the chat. No yes: answer questions, build nothing. (Stages 1 and 2 are done; on 1 January 2027 stages 3, 4 and 5 are under way on the owner's word, and the buildings have their final light, stage 6.) New art goes on GitHub only after the owner's yes to its picture.

## 1. The documents

| Document | What it is for | When to open it |
|---|---|---|
| `HELPER.md` | One page for a helper in the cloud with one task. It replaces this one and all others | First and only, when you were started as a cloud helper |
| `BAKING.md` | **The final light of the buildings (stage 6)**: claim, bake, wait without using anything, look, save, mark done, and what to do when it goes wrong | The only page for a helper who bakes |
| `SHARED_MACHINE.md` | What a helper needs on top when several share one machine: commands with their times, taking pictures, what to read for hedges, houses, townsfolk | After `HELPER.md`, when the coordinator says so |
| `handover/2027-01-02/` | The newest hand-over: state, all open items, the coordinator's prompt | Coordinator: first |
| `handover/2027-01-01/` | The owner's newest words, how the baked buildings work, pictures of what was approved (`approved/`) | Coordinator: second |
| `START.md` | This page | First, always, for everybody else |
| `board.py` | Shows, gives out and finishes tasks. `claim` prints the whole task | At the start and the end of every task, and for a note every hour |
| `BOARD.md` | The board as a page to look at. Made by `board.py`; never edit it, a line written into it is lost the next time. `[+]` means: a part is approved and on GitHub, the row says what is left | To see where the project stands |
| `GUIDE.md` | Rules, design, file formats, recipes, checks, fixes | By section, see part 3 below |
| `stages/stage_1.md` to `stage_6.md` | All tasks, step by step | Not needed when you have claimed a task: `board.py show S1-04` prints it. Read the top of a stage file when planning the stage |
| `BUILDINGS.md` | **How to make a building, outside and inside, at the approved quality**: the owner's rules, the catalogue, the steps, the checks, what is still to be made | Before you make or change any building |
| `SETS.md` | Every building: size, main light, plan, what makes it special; lots; buildings that were dropped | When you make a building, place buildings or change lots |
| `MODELS.md` | The owner's 91 finished models with size, settings and use; models still wanted | Before you model any furniture, station, prop or plant yourself |
| `assets/INTERIOR.md` | **Every piece there is for inside a building**, with pictures (`sheet_*.jpg`), and which of two alike to use. `python tools/world3d/asset_list.py --find "bed"` searches it | Before you furnish anything or make any new piece (the owner's rule) |
| `reference/` | Tested code for the hard parts | When a task says to copy from it. Do not rewrite it |
| `index.html`, `tavern.py`, `render.py` | The proposal and its demo tavern | To see the look we want |

The project's own `CLAUDE.md` still holds for everything outside this folder: how to run checks, how the game code is laid out. Where it describes how buildings and ground look or are drawn, `GUIDE.md` wins.

**If two documents disagree:** the owner's words in the chat, then the decisions in `GUIDE.md` section 1, then your task, then the rest of `GUIDE.md`, then `SETS.md` and `MODELS.md`. Tell the coordinator, so the wrong one gets corrected.

## 2. Your role

You were told which one you are. If not, you are a builder when you were given a task, and otherwise you only answer questions.

**Builder:** does one task.
1. Read `GUIDE.md` sections 1, 2 and 9 (section 9 is short: known trouble and its cure).
2. `python A:/IdleRealm/docs/plans/world_rebuild/board.py next`, then `claim <task> --as <your name>`.
3. Read what the task lists under **Read first**, and the row for your kind of work in part 3 below. Nothing more.
4. Do the steps, run every check, report with `done`. Then stop.

**Coordinator:** one at a time. Keeps the board, starts builders and reviewers, merges, talks to the owner.
1. Read `GUIDE.md` completely, and the top of the current stage file.
2. Check the weekly usage (`GUIDE.md` 2.5), then `board.py check`, `board.py stale` and `board.py next`.
3. Give out one task per agent with the prompts in part 4. At most three builders at once, and only one of them baking or converting models.
4. Go to the owner for tasks marked `gate: owner`, for the yes to the next stage, and when `GUIDE.md` tells you to ask. Write each decision into the table in `GUIDE.md` section 1.

**Reviewer:** looks at pictures with fresh eyes. Read only `GUIDE.md` 6.1, 6.2 and 6.5 and, for a building, its row in `SETS.md`. Look at the pictures. Answer PASS, or a list of faults with the place in the picture. Change nothing.

**Alone:** one agent may do all three. Be coordinator between tasks and builder during them, and start a fresh reviewer for each building.

## 3. What to read for which work

Always sections 1, 2 and 9 of `GUIDE.md`. On top of that:

| Your task is about | `GUIDE.md` | Also |
|---|---|---|
| Making a building | 5.1, 6, 7, 8.1, 8.2 | `SETS.md` 1 and the building's row; `MODELS.md` |
| Props, furniture, plants | 5.3, 6.1, 6.2 | `MODELS.md` |
| Converting the owner's models | 5.2 | `MODELS.md`, `reference/model_in.py` |
| Godot code for the 3D view | 3, 4, 8.3 | the formats in 5 that your task names |
| Light, hours, weather | 3.3, 5.5, 6.1 | `reference/set_lit.gdshader` |
| The town generator, lots, saves | 3.4, 5.1, 8.3 | `SETS.md` 1, 3 and 4 |
| Ground, water, landscape | 5.2, 5.4, 6 | |
| People, animals, enemies | 5.6 | |
| Speed, memory, size of the game | 8.4, 8.5 | `measurements.md` |
| Something looks wrong | 9, then 4 | |
| Which buildings are finished sets and which come from the kit | 12 | `SETS.md` top, hand-over part 4 |
| Buildings from the kit | 5.3, 6, 8.1, 12 | `SETS.md` row as the brief; `scripts/world3d/kit_house.gd` |

## 4. Prompts for the owner

Paste one line. Everything else is in the documents.

| You want | Say |
|---|---|
| To start or go on with a stage | `Read A:/IdleRealm/docs/plans/world_rebuild/START.md. You are the coordinator.` The longer prompt with the rules: `handover/2027-01-01/COORDINATOR_PROMPT.md` |
| One agent to do one task | `Read A:/IdleRealm/docs/plans/world_rebuild/START.md. You are a builder, name: opus-a. Take the next task.` |
| A certain task | the same, ending in `Take task S1-04.` |
| A second opinion on pictures | `Read A:/IdleRealm/docs/plans/world_rebuild/START.md. You are a reviewer. Look at <pictures> for <building>.` |
| To know where things stand | `Read A:/IdleRealm/docs/plans/world_rebuild/START.md. Tell me what is done, what is running, what waits for me.` |
| To hand over new models | `Read A:/IdleRealm/docs/plans/world_rebuild/START.md. I added models to the Colab folder. Add them to the plan.` |
| To change the plan | `Read A:/IdleRealm/docs/plans/world_rebuild/START.md. Change the plan: ...` |

## 5. For those last three

- **Where things stand:** the newest hand-over, then `board.py next`, `board.py list --state claimed`, `--state review`, `--state blocked`, and `BOARD.md`. Say it in plain words: what the owner can look at now, what waits for a yes, what is stuck. Build nothing.
- **New models:** compare `A:/IdleRealm/3d assets/Google Colab Assets/Outputs/` with the tables in `MODELS.md`. Add a row for each new one at the **end** of its table (baked buildings remember the order), take it off the lists of missing models, and name the tasks that should use it. Convert only if task S1-19 is done and the owner wants it now.
- **Changing the plan:** change every document that mentions the thing (search all of them), write the decision with its date into `GUIDE.md` section 1, run `board.py check` until it says SOUND, then `board.py board`. Tasks that are done stay as they are; new work becomes a new task with the next free number.
