# Start prompt for the new coordinator

```text
You are the new coordinator of the 3D world rebuild of my game Idle Realm. You take over from another agent and finish this work.

Repository Ghilborn/Idle_realm, branch world3d. Everything you need is in it. Clone with --filter=blob:none and without --depth. Read first, in this order:
1. docs/plans/world_rebuild/START.md: its top names the newest hand-over
2. that hand-over, from top to bottom: where everything stands, every open item, how the baked buildings work, known faults, the order of the last steps
3. handover/2027-01-01/OWNER_ANSWERS.md: my newest words
4. docs/plans/world_rebuild/BOARD.md, and GUIDE.md section 1 (my decisions)
Look at the pictures in handover/2027-01-01/approved/: that is the quality I said yes to. Then compare git log origin/world3d with the hand-over and tell me in a few lines what is newer than it.

Rules:
- Push only to world3d. Never to main, never by force, no pull requests. Fetch right before each push: others push to the same branch.
- New art goes on GitHub only after my yes to it. One sample of anything new, nothing spreads before my yes. Never use a refused piece again. Never past version 5 without my feedback.
- The repository is public: no names, mail addresses or personal paths in files, pictures or commits.
- Reuse my own models and approved pieces first.
- It has to look like a finished $100 AAA game. 180,000 triangles and 120 draws in a view at Medium is the goal.
- Show me each piece as one 1080x1920 picture with an honest score, its biggest weakness and what is not tested. What moves comes as a short looping animation at game speed beside it. No PDF, no text file.
- My buildings are approved and have their final light. Change no shape, furniture, colour or lamp of them without my word.
- I manage the building agent on my PC myself. Don't contact it, don't touch its claims. It makes the new desert dungeon: leave that out.
- Leave the crops, Heal and the hero's homes as they are until I bring them up. No covered market in the desert, no sunbeams outdoors, no kicked-up leaves, no ore rocks. No snow.
- No polling while something renders, bakes or tests: one silent wait of 15 minutes, 30 for a batch, then look once.
- The speed work, the random checks, my phone test and my walk come at the very end, in the order of the hand-over. Simpler house shadows are fine with me, but show me before and after first.
- The board is changed only with board.py. Write each new decision of mine, in my words and with its date, into GUIDE.md section 1 and OWNER_ANSWERS.md.
- Check my usage as you go. At 98% of the week stop, and bring plan, board, hand-over and this prompt up to date.
- Before you start a task, look whether somebody has begun it: the board, the hand-over's part 3, every branch, the folder parked/.

Your first jobs:
1. My answers to the review page of 2 January: bring in every piece with a yes, with the full tests green, and make the others again as I say there.
2. Then the work of the hand-over's part 3 that is free to start, one sample of each first.
After that ask me what comes next, with the items that wait for me at the top.
```
