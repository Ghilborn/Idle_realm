# Free animation libraries for Idle Realm (licence check, 2026-12-19)

Rule (CLAUDE.md): every third-party asset needs a licence that allows public release of the repo, CC0 preferred, listed in CREDITS.md.
Checked against the current pages named below. Some official pages (Adobe helpx, CMU mocap site) could not be fetched (HTTP 403 / certificate error); where so, the wording comes from search snippets or quoting pages and is marked "second-hand". Re-verify those before relying on them. Nothing was downloaded.

## Verdict table

| Library | Licence (page) | Raw files in public repo? | Commercial | Attribution | Rig / format | Verdict |
|---|---|---|---|---|---|---|
| Quaternius Universal Animation Library 1 (UAL1) | CC0, "free for personal, educational and commercial projects" (quaternius.com/packs/universalanimationlibrary.html; itch.io/quaternius) | Yes | Yes | None required (credit still polite) | Universal humanoid rig, FBX/GLB/Blend. 120+ clips; free "Standard" about 45, Pro $9.99, Source $14.99 | Best fit |
| Quaternius UAL2 | CC0 (quaternius.itch.io/universal-animation-library-2) | Yes | Yes | None | Same universal rig, FBX/GLB/Blend. 130+ clips; free Standard 42 (page) vs "about 70%" (Digital Production article, conflicting) | Best fit |
| Quaternius other packs (OpenGameArt "Idle, jump, punch, run, walk, work, death") | CC0 (OpenGameArt listing) | Yes | Yes | None | Quaternius character rigs | Minor extras only |
| KayKit Character Animations (Kay Lousberg) | CC0, "free for personal and commercial use, no attribution required" (kaylousberg.itch.io/kaykit-animations) | Yes | Yes | None | FBX/glTF, KayKit rig (legless chibi style, rig not documented) | Usable for reference/retarget, small set |
| Kenney Animated Characters 1/3, Mini Characters | CC0 (OpenGameArt / itch listings) | Yes | Yes | None | Tiny sets (idle, jump, run; Mini Characters 32 anims each) | Too small |
| CMU Mocap DB (mocap.cs.cmu.edu) | Own terms, second-hand: free for all uses, may be used in commercially sold products, may not resell the data itself even converted | Per search snippet "may be copied, modified or redistributed" but the exact page could not be fetched; resale ban means a repo of converted data is a grey area but non-commercial redistribution is stated as allowed | Yes (not as the data itself) | Requested credit to CMU | BVH (2,500+ files at 120 fps via cgspeed, "no use licence", unfixed joint flips); cgspeed BVH not under CC | Good for coverage; custom licence, not CC0 |
| "Massive Library of Free 3D Character Animations" (rancidmilk, itch.io) | CMU terms plus GPL for scripts; model CC0 | Redistribution allowed with terms passed on; not to sell alone | Yes | Credit mocap.cs.cmu.edu | 2,000+ CMU clips retargeted to Quaternius rig, glTF/FBX, 441-764 MB, root motion, some jitter, no fingers | Easier than raw BVH, same CMU caveats |
| Mixamo (Adobe) | Adobe terms. FAQ (community-quoted, 2022): usable in any creative project incl. commercial games, credit not required, but "the only thing you can't do is distribute the raw character and animation files" | NO raw clips | Yes, embedded in the product | No | Mixamo rig (matches our mixamorig bones) FBX | Fine to retarget and render sprites privately; do NOT commit the FBX/GLB clips |
| Rokoko free mocap (rokoko.com/mocap/free-mocap-assets) | Page says use "in any animation, VFX, game, 3D project, including commercial"; nothing on redistribution or attribution | Unknown; assume NO | Yes | Unknown | FBX/BVH, Rokoko skeleton | Same handling as Mixamo (private use only) unless Rokoko ToS says otherwise |
| Bandai Namco Motion Dataset | CC BY-NC 4.0 (GitHub README); scripts MIT | Repo allowed with credit, but NonCommercial | NO | Yes | BVH | Reject (NC) |
| Sketchfab animated humanoids | Per-model; CC0 ones not found, listings seen were CC-BY | Per model | Per model | CC-BY needs credit | glb | Not a source; check per model |
| OpenGameArt BVH | No CC0 BVH uploads found | n/a | n/a | n/a | n/a | Nothing useful |

## Coverage of our clips

UAL1 and UAL2 pages do not list clip names (only categories). Names below come from page categories and the itch/OpenGameArt/article descriptions, so confirm in the free Standard viewer before committing to a pack. "Unverified" means the category exists but which tier holds it is unknown.

| Our clip | UAL1/2 (CC0) | KayKit (CC0) | CMU / Mixamo |
|---|---|---|---|
| idle, walk, run | Yes (8-direction locomotion, jog, sprint) | Yes | Yes |
| slash 1h, combo | Yes (melee, 3/4-hit combos in UAL2) | Attack 1h | Yes |
| heavy 2h swing | Likely (UAL2 melee/sword; unverified) | Heavy Attack | Mixamo sword/greatsword; CMU limited |
| overhead chop (axe, pickaxe, bardiche, staff) | Not confirmed; farming "HARVEST" in free set | No | Mixamo/CMU partial (wood chop in CMU) |
| block with shield | Combat category; unverified | Block | Mixamo |
| bow shoot | Combat/gun actions; bow unverified | Shoot 2h Bow (v1.2) | Mixamo |
| spell cast | Unverified | No | Mixamo / Rokoko magic pack |
| die | Yes (death) | Defeat | Yes |
| sit and drink | Sitting + drinking (UAL2 civilian) | Laying down only | Mixamo |
| fishing (cast/wait/nibble/fight/hoist/carry) | UAL2 has a fishing category (clips unverified; fight/hoist likely missing) | No | Mixamo: none known; CMU: no |
| torch carry | Not seen | No | No (use idle/walk plus prop in hand) |
| emotes | Yes (idles and emotes, wave) | Cheer, wave, dance | Yes |
| crafting hammer/anvil/loom | No (we already have custom hammer) | Interact only | Partial |
| farming | UAL2 farming category | Pick up | Partial |
| carrying | Unverified | Pick up | Mixamo |
| climbing | Parkour in UAL2; KayKit Climbing | Yes | Yes |
| swimming, crawling | UAL1 yes | No | Mixamo |

## Retarget notes

- Our bodies are Meshy `mixamorig` rigs. Mixamo clips need no retarget (same bone names), but cannot be committed. Process raw clips outside git and commit only the rendered voxel sprites (Mixamo FAQ: the ban is on distributing raw character/animation files; rendered sprites embedded in a game are the allowed use; second-hand wording, re-read the live helpx FAQ before relying on it).
- UAL / KayKit / CMU are not mixamorig. Plan: a bone-name map to mixamorig in the `meshy_anim/rigkit.py` style (never pose by bone axes; the glTF import axes are arbitrary), rest-pose alignment per limb, then `Rig.audit` as the quality gate. CMU BVH is 120 fps with joint flips: resample to 30 fps and fix flips.
- UAL ships root motion on locomotion (v2.0); for in-place sprites strip root translation.
- The UAL rig has fingers/hands tuned for props; weapon grips will still need our own per-prop hand placement.

## Risks

- UAL free tiers are partial: chop, bow and fight-hoist clips may sit in the paid Source tier. Source is $14.99 (UAL2) / $14.99 (UAL1) CC0 once bought, which is still redistributable (CC0).
- Page counts disagree (UAL2 free 42 clips vs "about 70%"); check the viewer.
- CMU: custom terms, resale clause, and the exact page was unreachable; keep it out of the repo unless the CMU text is re-read.
- Mixamo/Rokoko terms could change; keep only derived sprites.
- Torch carry, fishing fight/hoist, loom, anvil remain custom work in any case.

## Recommendation

1. Use Quaternius UAL1 + UAL2 (CC0) as the primary source for locomotion, combat, death, sit/drink, emotes, farming and the fishing basics. Buy Source ($14.99 each) if the free tier lacks bow/chop/fishing clips; CC0 means the raw files may sit in the repo, with a CREDITS.md entry.
2. Add KayKit (CC0) for block/heavy/bow references if useful.
3. Use Mixamo only for gaps (spell cast, bow, shield block), kept out of git, committing only rendered sprites.
4. Skip Bandai Namco (NC), Sketchfab (per-model, mostly CC-BY) and OpenGameArt BVH. Use CMU only if still needed after the above, after re-reading its terms.
5. Keep hand-authoring chop, torch carry, fishing fight/hoist, loom and anvil with the existing `create_body_animation` pipeline.

## Sources

- https://quaternius.com/packs/universalanimationlibrary.html
- https://quaternius.com/packs/universalanimationlibrary2.html
- https://quaternius.itch.io/universal-animation-library-2
- https://quaternius.itch.io/universal-animation-library/purchase
- https://digitalproduction.com/2026/02/10/130-animations-one-rig-zero-drama/
- https://kaylousberg.itch.io/kaykit-animations
- https://opengameart.org/content/animated-characters-1 and https://kenney-assets.itch.io/animated-characters-3
- https://community.adobe.com/t5/mixamo-discussions/mixamo-faq-licensing-royalties-ownership-eula-and-tos/td-p/13234775 (official helpx FAQ returned 403)
- https://mocap.cs.cmu.edu/resources.php (not fetchable here; wording via search results), https://rancidmilk.itch.io/free-character-animations
- https://www.rokoko.com/mocap/free-mocap-assets
- https://github.com/BandaiNamcoResearchInc/Bandai-Namco-Research-Motiondataset
