# 02 — Side Activities (citywide, repeatable)

Ten side activities (SA-001…SA-010). All are designed to be *systemic* (reusable in any neighbourhood) and to reinforce the pillars (mobility, community, rooftops, adda, markets). Neighbourhood-specific placements are in `docs/missions/03-neighbourhood-activities.md`. Reward values are placeholders (৳ BDT). `[TV-GEO]`/`[TV-LANG]` tags per the convention in `docs/story/00-overview-and-pillars.md`.

Common fields: **Unlock**, **Loop**, **Scoring**, **Rewards**, **Fail**, **Systems needed**.

## SA-001 — Goli Race (গলি রেস): rickshaw & CNG lane races
- **Unlock:** after M-001 (CNG) / M-005 (rickshaw-van); organiser: Imran or a stand captain.
- **Loop:** Short checkpoint races through lanes and under pillars; vehicle classes separated (rickshaw, CNG, bicycle). Pedestrian-heavy lanes → "clean run" bonus rewards courtesy.
- **Scoring:** time + clean-run multiplier (no pedestrian contacts) + style (lane squeeze). No points for harm.
- **Rewards:** ৳300–1200, cosmetics (rickshaw art panels), stand reputation.
- **Fail:** collisions above threshold → disqualified; time-out.
- **Systems needed:** `vehicle.rickshaw`, `vehicle.cng`, `vehicle.bicycle`, `traffic.ai` (reduced density mode), `npc.crowd`, `ui.race_hud`, `economy`, `weather` (optional rain variant).
- **Note:** Depict as friendly neighbourhood time-trials, not illegal street racing glorification; police patrols may fine, not chase lethally.

## SA-002 — Adda Hours (আড্ডা): tea-stall conversations
- **Unlock:** after M-004.
- **Loop:** Sit at a tea stall; choose topics (cricket, fare hikes, film, neighbours); NPC dialogues branch; collect "rumour" cards that become leads (mission hints, discounts, hidden activities).
- **Scoring:** relationship points per NPC; quizzes on local trivia (fictional).
- **Rewards:** leads, Standing, free tea (stress reduction), cosmetic (cups).
- **Fail:** None (soft: bored NPC leaves).
- **Systems needed:** `npc.dialogue` (multi-speaker), `npc.schedule`, `ui.dialogue`, `audio.ambient`, `economy` (tea price), rumour/lead database.

## SA-003 — Rooftop Cricket (ছাদে ক্রিকেট) / Street Tape-ball (টেপ বল)
- **Unlock:** after M-003 (Imran).
- **Loop:** Tape-ball cricket on rooftops (ball losses into lane = penalty), or street matches with lane rules ("one-tip-one-hand", "ball in drain = out" — local rules vary `[TV-LANG]`). Play as batter/bowler/fielder in short formats (2–3 overs).
- **Scoring:** runs/wickets, community cheers; "fair play" bonus.
- **Rewards:** Standing (rooftop crew), bats/gear cosmetics, unlock rooftop shortcuts.
- **Fail:** lose match (no penalty beyond bragging), window smash incidents (collateral cost ৳).
- **Systems needed:** `minigame.cricket` (timing-based), `traversal.rooftop` (retrieval), `npc.crowd`, `audio.ambient`, `physics.ball_light`.
- **Note:** Matches may reference national cricket fever (NE-006); no real players/teams named.

## SA-004 — Ghuri & Patang (ঘুড়ি): kite flying
- **Unlock:** after M-003; seasonal boost in winter/Sakrain-like events (NE-007) `[TV-LANG]`.
- **Loop:** Fly kites from rooftops; control tension and wind; tag friendly "kite duels" using plain thread (no glass-coated string). Collect kite spools; paint your own kite.
- **Scoring:** altitude, duel wins, crowd applause.
- **Rewards:** kite designs, Standing, ambient sky density in your neighbourhood.
- **Fail:** kite lost; (hazard) power-line snagging triggers a "don't touch the wires" safety beat.
- **Systems needed:** `wind.system` (local wind field), `minigame.kite_control`, `traversal.rooftop`, `npc.crowd`, `audio.ambient`, `sky.props`.
- **Note:** `[TV-LANG/LEGAL]` Glass-coated *manja* is a real hazard; depicted only as a cautionary prop (see `docs/story/05-cultural-authenticity-checklist.md` §H).

## SA-005 — Bazar Run (বাজার): errands & bargaining
- **Unlock:** after M-002.
- **Loop:** Shopping list from a character (e.g., Nila's mother; Rahela's stall). Buy items from different vendors; bargain by timing & tone; price varies by time-of-day and weather; quality check (smell/feel/ visual) minigame (fish/veg/fruit).
- **Scoring:** total spend vs. budget, quality %.
- **Rewards:** ৳, Standing with vendors, recipes (cooking buffs).
- **Fail:** over budget, wrong item (soft: retry).
- **Systems needed:** `economy.fare`/`economy.market`, `minigame.bargain`, `minigame.quality_check`, `npc.schedule`, `ui.shopping_list`.
- **Note:** No real prices committed until `[TV-GEO]` check.

## SA-006 — Tiffin Run (টিফিন ক্যারিয়ার): lunch-delivery routes
- **Unlock:** after M-001 (Mitu).
- **Loop:** Pick up tiffin carriers (stacked tiffin boxes) from a home kitchen and deliver to office workers before noon; avoid spills; route planning (offices in Agargaon / Mirpur 10 area).
- **Scoring:** on-time, spill-free, tips.
- **Rewards:** ৳300–900, Standing, unlock Mitu's side stories.
- **Fail:** spilled/late batch.
- **Systems needed:** `vehicle.bicycle`, `vehicle.rickshaw`, `item.condition` (spill), `traffic.ai`, `npc.schedule` (office lunch hours), `ui.waypoint`, `minigame.balance`.
- **Note:** Part-time student work is depicted ethically (see CH-007 note).

## SA-007 — Current Aashbe (কারেন্ট আসবে): load-shedding fixes
- **Unlock:** after M-002 (Shaheen).
- **Loop:** During blackouts, help shops/households: reconnect a generator, replace an IPS battery, deliver candles/lamps, safely handle wiring (safety messaging).
- **Scoring:** time to restore, safety rating.
- **Rewards:** ৳, Standing, discounted fixes; unlock lamps as light sources.
- **Fail:** unsafe action → minor shock penalty (non-lethal) and Shaheen scolds.
- **Systems needed:** `power.loadshedding`, `minigame.wiring_safe`, `npc.dialogue`, `lighting.dynamic`, `audio.ambient`.

## SA-008 — Fare Tales (ভাড়া): passenger rides
- **Unlock:** after M-001; improved with vehicle ownership.
- **Loop:** Rickshaw/CNG fares with procedurally generated passengers (students, office workers, mothers with children, elderly). Mini-conversations; choose route; handle detours, weather.
- **Scoring:** satisfaction rating, time, fare.
- **Rewards:** ৳, Standing, vehicle art unlocks, passenger stories (branching micro-narratives).
- **Fail:** rude behaviour/bad rating; passenger drop-off.
- **Systems needed:** `vehicle.rickshaw`, `vehicle.cng`, `economy.fare`, `npc.dialogue` (ride chatter system), `traffic.ai`, `ui.waypoint`, `weather` (rain increases demand).

## SA-009 — Metro Rush (মেট্রো): commuter help
- **Unlock:** after M-006.
- **Loop:** At stations, help commuters (lost items, fare-gate issues, directions), assist elderly/disabled passengers, manage queue conflicts diplomatically.
- **Scoring:** helped count, calm score.
- **Rewards:** Standing (AGA/MIR10/PAL), cosmetic (commuter bag), unlock metro shortcuts.
- **Fail:** none (soft).
- **Systems needed:** `transit.metro`, `npc.crowd`, `npc.dialogue`, `ui.dialogue`, `audio.ambient`.
- **Note:** `[TV-GEO]` station facilities and ticketing details; fictional livery/branding.

## SA-010 — Street Food Crawl (খাবার): fuchka, jhalmuri, chotpoti & more
- **Unlock:** after M-002.
- **Loop:** Follow a food guide NPC (or hand-drawn map) through stalls; mini-games: eat challenge (spice meter), mix your jhalmuri order, balance fuchka crunch timing.
- **Scoring:** completion, "taste notes" collected.
- **Rewards:** recipe cards, minor temporary buffs, vendor Standing.
- **Fail:** none (humorous consequences e.g. extra-spicy).
- **Systems needed:** `economy.market`, `minigame.food_prep`, `npc.dialogue`, `ui.collection`.
- **Note:** `[TV-LANG]` correct dish names, serving styles; no mocking of food.

## Summary table
| ID | Name | Unlock | Primary systems | Difficulty |
|----|------|--------|-----------------|------------|
| SA-001 | Goli Race | M-001/M-005 | Vehicles, traffic | 2–4 |
| SA-002 | Adda Hours | M-004 | Dialogue | 1 |
| SA-003 | Rooftop/Tape-ball Cricket | M-003 | Minigame, traversal | 2 |
| SA-004 | Ghuri & Patang | M-003 | Wind, minigame | 2 |
| SA-005 | Bazar Run | M-002 | Economy | 1–2 |
| SA-006 | Tiffin Run | M-001 | Bicycle, timing | 2 |
| SA-007 | Current Aashbe (power fixes) | M-002 | Power, minigame | 2 |
| SA-008 | Fare Tales | M-001 | Fare, dialogue | 1–3 |
| SA-009 | Metro Rush | M-006 | Transit, crowd | 1 |
| SA-010 | Street Food Crawl | M-002 | Economy, minigame | 1 |

## Data stub (side activity)
```yaml
id: SA-003
type: side
title: { en: "Rooftop Cricket", bn: "ছাদে ক্রিকেট" }
unlock: { all: [ { flag: FLAG_M003_DONE } ] }
repeatable: true
cooldown_min: 10
rewards: { cash_bdt: [100, 400], standing: [ { area: any, delta: 2 } ] }
systems_needed: [ minigame.cricket, traversal.rooftop, npc.crowd ]
```
