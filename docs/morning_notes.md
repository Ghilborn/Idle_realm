# Morning notes (overnight work on the character AI)

## What changed
- **Tasks tab:** sliders are gone. Each activity has a checkbox; direction controls are removed. Three new checkboxes: Socialise, Train, Home life.
- **A life of their own:** needs (Company, Fun, Comfort, Purpose, Safety), mood with reasons, up to three wishes, one lifelong dream, a day rhythm, friendships with townsfolk, training at the guilds, and decorating the house (14 new pieces, garden pieces visible outside). Details and the research behind it: `docs/ai_overhaul.md`.
- The top of the Tasks tab shows how the hero feels, what is on their mind, their needs, dream, wishes and who they know. Beside each ticked activity it says how keen they are right now.
- The log (and on-screen messages, in lilac) says why the hero changes what it is doing, when wishes come true, and when friendships grow.

## How the hero spends a day now (simulation, 3 game hours, everything ticked, 700 gold)
| Activity | Share |
|---|---|
| Crafting | 18% |
| Exploring | 15% |
| Town runs (selling, banking, shopping) | 12% |
| Gathering (chopping, mining, fishing, looking for spots) | 24% |
| Fighting, fleeing, bandaging | 17% |
| Training at the guild | 4% |
| Home and building the house | 2% |
| Chatting | 0.3% (raised after this run: company now drains faster) |

In that run the hero bought and built a cottage, fulfilled 4 wishes, died twice and averaged a "Happy" mood. The first version spent 65% of its time crafting and lost its house money on cloth; the fixes were a variety rule (an activity that has had more than its fair share of recent time palls), saving for the house, and playing safer after being hurt.

**Not verified:** I have only watched it in simulation and screenshots, not on a phone, and only on two world seeds. Chatting was still rare in the last run; I made company drain faster afterwards but did not re-run the simulation.

## Things for you to decide (blockers and open questions)
1. **Unticked means never.** An unticked activity is not done at all (except fighting for coin when a tool is needed). Is that what you want, or should the hero occasionally do unticked things on a whim?
2. **Day and night.** The hero has a daily rhythm (24-minute days) but the screen does not darken at night. Do you want a visible day/night tint?
3. **Tavern.** There is no tavern or inn in town; company comes from chatting to townsfolk where they stand. A tavern building would give evenings a home. It changes the town layout, so I left it for your say-so.
4. **Inside the house.** Indoor decorations (rug, hearth, paintings...) raise Comfort and are listed on the Home tab, but only garden pieces are drawn. Drawing interiors needs art and APK space (about 30 KB free).
5. **Magic items** (from your approved list) are still to do; I spent the night on the AI as asked.
6. **Double Shot at 30% or 40% Archery?** Currently 30%.
7. **Time away** uses the new drives but does not simulate chats or training in detail (a town run counts as some company and a night at home).

8. **APK size.** The build was 13 KB over the 30 MiB limit, so I lowered the image quality of 12 character sheets again (0.54 -> 0.49). About 20 KB is free. Please look at the characters on your phone; if they look rough, something else has to go (or the limit has to rise) before any more art is added.

## How to tune
All numbers are in `data/life.json`. `tools/sim_life.gd` prints where a hero's time goes over a few hours of play.
