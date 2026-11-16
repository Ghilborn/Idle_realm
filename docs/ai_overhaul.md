# Character AI overhaul: a life of their own

## What other games do (research)

| Game | Idea | What Idle Realm takes from it |
|---|---|---|
| **The Sims** | Characters have *motives* (hunger, fun, social, comfort...). Objects and activities *advertise* how much of each motive they refill; a Sim scores the options and picks **among the best few, not always the top**, so behaviour doesn't look robotic. Will Wright had to make the autonomy *worse* because early on anything the player did was worse than autopilot. | Needs that drain and refill; a low need raises the pull of whatever refills it; the choice is a weighted pick among the top options. |
| **The Sims 2/3** | *Wants and fears* (short-term wishes rolled from personality and circumstances) and a *lifetime aspiration* that colours them. | Up to three **wishes** at a time and one lifelong **dream**. |
| **RimWorld** | *Thoughts* ("ate without a table", "made a friend") each add or subtract mood for a while; mood affects behaviour; high mood grants "inspirations". | **Thoughts** with a mood value and a lifetime; a happy hero learns skills faster. |
| **Dwarf Fortress** | Needs are tied to personality (a social dwarf needs company more); unmet needs cause distraction; memories shape the character. | Need drain rates come from personality traits; friendships and grudges are remembered. |
| **Majesty** | Heroes have their own minds; the player only *nudges* (reward flags) rather than commanding. | The player ticks **what the hero may spend time on**; how much and when is the hero's business. |
| **Stardew Valley / Animal Crossing** | Daily schedules and friendship levels with townsfolk make a place feel lived in. | A day rhythm (morning, midday, evening, night) and **friendship levels** with named townsfolk. |
| Utility AI + planning (general) | Utility scoring is good at "what now?", poor at long-term goals; layer goals on top. | Wishes and the dream sit above the existing utility scoring and boost the matching drives. |

Sources: Game Maker's Toolkit "The Genius AI Behind The Sims"; PC Gamer (Will Wright on Sims autonomy); RimWorld wiki (Thoughts); PC Gamer / Tarn Adams on Dwarf Fortress needs; r/gameai on utility AI and planners.

## How it works now (scripts/hero/life.gd, data/life.json)

1. **Interests (the player's part).** Each activity on the Tasks tab has a checkbox: Explore, Gather (Mining, Lumberjacking, Fishing), Combat, Craft (four trades), Build, plus Socialise, Train and Home life. No sliders, no direction controls.
2. **Needs.** Company, Fun, Comfort, Purpose, Safety (and Energy = stamina). They drain with time at rates set by personality, and are refilled by doing things: chats refill Company, new places refill Fun, home refills Comfort, achievements refill Purpose, time and town refill Safety.
3. **Drives.** Every few seconds the hero works out how keen it is on each ticked activity: its base level x need pressure x wish boost x dream boost x satiation (a long spell of one thing palls) x time of day. The result goes into the old priority numbers, so every existing system (the planner, time away, crafting, housing) keeps working.
4. **Mood and thoughts.** Mood = needs + passing thoughts. It is shown at the top of the Tasks tab with what is behind it. Happy heroes learn up to 15% faster; miserable ones 10% slower.
5. **Wishes.** Small self-set goals: reach the next 5% in a skill, save up gold, a home of my own, a particular piece for the house, a bigger house, see somewhere new, make a friend, defeat some monsters (or settle a grudge), train, see a quest through. A wish boosts its activity by 60% and gives a mood lift when it comes true; it lapses after 90 minutes.
6. **The dream.** One of eight lifelong aspirations, chosen from class, ticked interests and personality: Master of the Craft, Salt of the Earth, Lord of the Manor, Monster Slayer, Mapper of the Realm, Tycoon, Archmage, Folk Hero. Progress is shown as a percentage, with a log entry at each quarter.
7. **Day rhythm.** A 24-minute day: mornings favour work, evenings company and home, nights home.
8. **Social life.** A lonely hero seeks out a townsperson for a chat (speech appears over both heads). Chats build friendship: Stranger -> Acquaintance -> Friend -> Close friend. Friends sometimes give small gifts and pass on rumours.
9. **Training.** Between fights the hero practises at the Warriors', Rangers' or Mages' Guild: safe skill gain, at a cost in stamina. Most tempting when the skill is low or the hero is shaken.
10. **Home and decorating.** 14 new pieces (table and chairs, rug, curtains, bookshelf, hearth, paintings; and for the garden: flower beds, vegetable patch, bench, woodpile, lantern post, scarecrow, bird bath, well). Each adds Comfort points; the house is rated Bare / Plain / Cosy / Homely / Splendid. Garden pieces stand visibly round the house. The hero gets them one wish at a time, made at a workshop or bought, with a personal taste per hero. A comfortable home refills Comfort faster and pulls the hero home in the evening.

## Tuning

Everything numeric is in `data/life.json` (need drain times, wish boost, day length, friendship levels, training) and `data/housing.json` (decor pieces). `tools/sim_life.gd` prints where a hero's time goes over a few hours.
