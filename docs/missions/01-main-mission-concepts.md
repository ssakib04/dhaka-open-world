# 01 — Main Mission Concepts (Mirpur 10/11, Pallabi, Agargaon)

Ten main missions (M-001…M-010) covering Acts I–III of "The Water Ledger" (see `docs/story/01-storyline.md`). Location IDs (`L-###`) are defined in `docs/missions/03-neighbourhood-activities.md`. Real-world landmark *types* are used; any real-specific claim is tagged `[TV-GEO]` = **TO VERIFY with DOW Geo Researcher**. All cash values are design placeholders (৳ BDT).

Legend — Difficulty 1–5. "Systems needed" uses the taxonomy in `docs/missions/00-mission-framework.md` §12.

## Mission index
| ID | Title (en / bn) | Act / Chapter | Area | Playable | Core verbs | Diff |
|----|-----------------|---------------|------|----------|------------|------|
| M-001 | Morning Fare / ভোরের ভাড়া | I / CHAP-01 | Pallabi → Mirpur 10 | Nila | Drive, deliver, tutorial | 1 |
| M-002 | Power's Gone / কারেন্ট গেল | I / CHAP-02 | Mirpur 11 | Nila | Social, stealth-lite, defend | 2 |
| M-003 | Roof Rules / ছাদের নিয়ম | I / CHAP-02 | Mirpur 11 | Imran | Rooftop chase, traversal | 2 |
| M-004 | Adda / আড্ডা | I / CHAP-03 | Mirpur 10 | Nila (+Imran) | Dialogue, listening, choice | 1 |
| M-005 | Circle Gridlock / গোল চত্বরের জ্যাম | I / CHAP-03 | Mirpur 10 → Pallabi | Nila/Imran | Navigation, delivery, time | 3 |
| M-006 | Photocopy Row / ফটোকপির সারি | II / CHAP-04 | Agargaon | Nila (+Imran) | Infiltrate (social), choice | 3 |
| M-007 | Taltola Tonic / তালতলা | II / CHAP-05 | Agargaon market | Nila | Foot chase, crowd | 3 |
| M-008 | Pillar Run / পিলার রান | II / CHAP-06 | Mirpur Rd corridor | Nila + Imran | Tail, vehicle blockade, choice | 4 |
| M-009 | Flood Tide / জোয়ার | III / CHAP-08 | All four areas | Nila + Imran | Rescue, defend, community | 4 |
| M-010 | Open the Ledger / খাতা খোলা | III / CHAP-09 | Mirpur 10 → Pallabi → Agargaon | Nila + Imran | Broadcast, traversal, finale | 5 |

Citywide placeholder slots (not designed here): **M-011…M-014** (Act II expansion to other districts), **M-015…M-016** (Act III citywide aftermath). Reserved IDs.

---

## M-001 — Morning Fare (ভোরের ভাড়া)
- **Type/Chapter:** main / CHAP-01. **Area:** AREA-PAL → AREA-MIR10. **Characters:** CH-001, CH-004, CH-007, CH-010 (cameo), CH-008 (traffic post cameo).
- **Time/Weather:** 06:30–09:00, clear/hazy, heavy traffic; power on. **Start:** L-001 (Dewan Garage), walk-in marker.
- **Synopsis:** First working morning. Dewan Bhai hands Nila a CNG and a plastic-wrapped pump part for Shaheen Mistri's workshop near the Mirpur 10 circle (L-017). On the way she picks up a commuter (office clerk heading for Agargaon) whose chatter seeds the world: load-shedding schedules, rumours of flooding, SNG banners. Mitu (tiffin runner) swerves by bicycle and hands Nila a lunch box.
- **Stages/Objectives:**
  1. `goto` L-001; talk to Dewan Bhai (`talk`).
  2. `drive` CNG to L-004 (CNG filling station): learn fuelling queue (short minigame).
  3. `pick up passenger` (fare system tutorial; haggle vs. meter).
  4. `drive` along the Mirpur Rd corridor to L-010 vicinity: lane-filtering, honk language, traffic-sergeant gestures (L-010 post, CH-008).
  5. `deliver` part to L-017; keep part dry (puddle hazard).
- **Optional bonuses:** deliver under 14 min; no collisions; fair-fare rating.
- **Fail states:** `TIME_OUT` (soft: reduced reward, Dewan Bhai grumbles), `ITEM_DAMAGED` (part wet → Shaheen repairs; reward −), `COLLATERAL` (tutorial warns; 3rd hit restarts stage).
- **Rewards:** ৳600; Standing PAL +5, MIR10 +2; unlock `mechanic.fare_system`, `ui.map_hints`, fast-travel node "CNG stand".
- **Flags:** `FLAG_M001_DONE`.
- **Systems needed:** `vehicle.cng`, `traffic.ai`, `traffic.signals_and_gestures`, `npc.crowd`, `npc.dialogue`, `economy.fare`, `ui.waypoint`, `audio.radio`, `audio.ambient`, `save.checkpoint`, `police.heat` (passive; no pursuit), `weather` (clear/hazy only), `time.tod`. Minigames: fuel queue, fare haggle.
- **Notes:** Tutorial for driving, map, fare. Keep traffic dense but readable. `[TV-GEO]` real route Pallabi→Mirpur 10 along Mirpur Rd/Begum Rokeya Sarani; verify road names, direction, and distance.

## M-002 — Power's Gone (কারেন্ট গেল)
- **Type/Chapter:** main / CHAP-02. **Area:** AREA-MIR11. **Characters:** CH-001, CH-014 (Jamal Mia), CH-023 (Gola), CH-012 (Shaheen, voice-only), CH-002 (end).
- **Time/Weather:** 18:30–20:30, humid; **forced load-shedding at 19:00** across the bazaar. **Start:** L-020 (Mirpur 11 bazaar), auto on arrival after M-001 + 1 in-game day or player-trigger.
- **Synopsis:** While Nila shops for her mother, the power cuts. Stalls light candles and run generators. Gola Sarder, a PKS stand-collector, demands "fees" from Jamal Mia; the dispute turns heated in the half-dark. Nila can de-escalate by talk, pay from her own pocket, rally onlookers with phone torches, or use Shaheen's call to restart Jamal's generator and move stall to lit area.
- **Stages:**
  1. `goto` L-020; `collect` groceries (bargaining minigame).
  2. Event NE-001 fires: lights out; `talk` to Jamal.
  3. `choice`: (a) Pay 200 ৳ (standing −, low drama), (b) Talk down Gola (skill: Bargain), (c) Rally crowd (needs Standing MIR11 ≥ 10 or passed bargaining), (d) Physical shove (heat_pks +2, collateral risk).
  4. `evade` as Gola's friends arrive; Imran's whistle from rooftop signals an exit.
- **Fail:** `PLAYER_DOWN` (unlikely; soft-retry), `COLLATERAL` (smashed stalls → standing −).
- **Rewards:** ৳300 (or less if paid), Standing MIR11 +5…+10; unlock Shaheen contact; `FLAG_M002_DONE`, `FLAG_M002_OUTCOME_{PAY|TALK|RALLY|SHOVE}`.
- **Systems needed:** `power.loadshedding` (per-area blackout w/ generators, candles), `npc.crowd` (dense, schedule shift), `npc.dialogue` w/ skill checks, `stealth` (light), `pks.heat`, `weather` (humid), `audio.ambient` (generators, voices), `ai.follow_tail` (collector group), `minigame.bargain`, `lighting.dynamic` (candles, torches).
- **Notes:** Non-lethal. The mission should also work with zero combat. `[TV-GEO]` verify Mirpur 11 bazaar layout types (covered/open sections, access lanes).

## M-003 — Roof Rules (ছাদের নিয়ম)
- **Type/Chapter:** main / CHAP-02. **Area:** AREA-MIR11. **Playable:** Imran (CH-002).
- **Time/Weather:** 19:20–20:30, blackout continues; clear night with ambient kites. **Start:** automatically after M-002 (switch to Imran).
- **Synopsis:** Imran, a scrap-paper buyer on the side, bought a waterlogged file box from a closed contractor's storeroom (L-025 Pump House #7 area). Two PKS men want it. He flees from L-025 over tin roofs and water tanks, across the rooftops of Chowdhury Mansion (L-023), and must deliver the box to Nila at his garage (L-022) without getting the pages wet. Tutorial for rooftop traversal with kite-string and clothesline obstacles; tea-stall rooftop kids guide him.
- **Stages:**
  1. `traverse` rooftops L-023 cluster (jump, climb, balance on pipes, crawl through water tank room).
  2. `evade` chasers (PKS pair) using vertical separation and noise; use clothesline swing/shortcut.
  3. `goto` L-022; `deliver` ledger box; `talk` with Nila (first read of the pages).
- **Optional:** keep box dryness > 70%; no neighbours disturbed (noise meter); gather 3 kite spools (side collectable).
- **Fail:** `ITEM_DAMAGED` (<30% → pages smudged, lose 1 key page; reduces later options), `DETECTED` (restart stage), `PLAYER_DOWN` (fall; retry checkpoint).
- **Rewards:** ৳0 (story), Standing MIR11 +5; unlock Imran switch, rooftop traversal, safehouse L-022; `FLAG_M003_DONE`, `VAR_LEDGER_PAGES` (set 12 – smudge count).
- **Systems needed:** `traversal.rooftop` (jump/climb/vault, ledge animation set), `stealth`, `npc.dialogue`, `ai.follow_tail` (rooftop-aware pathing for chasers), `audio.ambient`, `power.loadshedding`, `item.condition` (dryness meter), `camera.chase_traversal`, `save.checkpoint`.
- **Notes:** Rooftop collision/navmesh is a major risk; propose authored rooftop "route graph" + free-roam fallback. `[TV-GEO]` building height/clustering in Mirpur 11 residential area; fictional composite acceptable.

## M-004 — Adda (আড্ডা)
- **Type/Chapter:** main / CHAP-03. **Area:** AREA-MIR10. **Characters:** CH-003, CH-001, CH-002, CH-005 (via radio), CH-006 (phone cameo), CH-008 (customer).
- **Time/Weather:** 17:00–20:00, overcast; light drizzle. **Start:** L-011 (Apa'r Cha).
- **Synopsis:** Over milky tea and biscuits, Nila, Imran, and Rahela Apa read the ledger pages. Regulars' chatter (cricket, jam, fares) hides clues: tea-stall "adda" system introduced — Nila can eavesdrop/join conversations to learn names and rumours. Radio Jhilmil's late show plays in the background; Ayu's voice teases a "story nobody asked about". Kamal Chacha is named via a stamp on a page.
- **Stages:**
  1. `talk` with Rahela (tutorial for adda: join/listen/contribute).
  2. `collect` rumours from three tables (A–C); each gives a lead (Agargaon annex, Reza's name, SNG pumps).
  3. `operate`: examine ledger on table with Imran; minigame match stamps/ numbers (light puzzle).
  4. `choice`: show pages to (i) Inspector Tanvir (CH-008), (ii) Ayu (radio), (iii) nobody. Sets `FLAG_SHOWED_{POLICE|RADIO|NONE}`.
- **Fail:** None (non-fail social mission); missed rumours reduce later hints.
- **Rewards:** ৳0; Standing MIR10 +10; unlock Adda system, safehouse L-011, contact: Ayu/Tanvir per choice; `FLAG_M004_DONE`.
- **Systems needed:** `npc.dialogue` (multi-speaker, ambient eavesdrop), `npc.schedule`, `ui.dialogue` (choice wheel), `audio.radio`, `audio.ambient`, `weather.rain` (drizzle), `minigame.stamp_match`, `economy` (tea purchase), `cutscene` (light).
- **Notes:** This is the "heart" mission. Needs strong writing/VO. `[TV-LANG]` all dialogue.

## M-005 — Circle Gridlock (গোল চত্বরের জ্যাম)
- **Type/Chapter:** main / CHAP-03. **Area:** AREA-MIR10 → AREA-PAL. **Characters:** CH-001, CH-002, CH-012, CH-008, CH-023.
- **Time/Weather:** 14:00–17:30; afternoon downpour begins mid-mission (water_level 1→2 in Pallabi low lane). **Start:** phone call from Shaheen.
- **Synopsis:** Pallabi's canal-side lane (L-006) is filling. Shaheen has a portable pump but it's stuck in Mirpur 10's gridlock at the circle (L-010). Nila must reroute the pump (and Shaheen) through backlanes, footbridge, and rickshaw-van relay while PKS stand-men (Gola) block the stand and Inspector Tanvir directs traffic. Imran clears a path by organising rickshaw-puller 'relay'.
- **Stages:**
  1. `goto` L-017 (Shaheen). Choose transport: CNG (fast, stuck), rickshaw-van (slow, lane-friendly), bicycle (carry limit).
  2. `drive` through circle: navigate rerouting (`traffic` events: VIP-style closure NE-003 optional).
  3. `talk`/`choice` at PKS stand (L-016): bribe (−standing), persuade (Standing MIR10 ≥ 20), or detour (+time).
  4. `deliver` pump to L-006; `operate` pump minigame; `defend` for 90 s as water rises (neighbours help).
- **Optional:** save 3 shops' stock (move sacks).
- **Fail:** `TIME_OUT` (lane floods fully → lose rewards, extra cleanup scene), `ITEM_DAMAGED` (pump sensitivity), `COLLATERAL`.
- **Rewards:** ৳800; Standing PAL +10, MIR10 +5; unlock `vehicle.rickshaw_van`; `FLAG_M005_DONE`; sets `VAR_PKS_HEAT` +1 (Rubi alerted).
- **Systems needed:** `traffic.ai` (gridlock simulation, dynamic closures), `traffic.signals_and_gestures`, `vehicle.cng`, `vehicle.rickshaw`, `vehicle.van`, `vehicle.bicycle`, `weather.rain`, `weather.waterlogging` (level 1–2; wading speed), `police.heat` (light), `pks.heat`, `npc.crowd`, `npc.dialogue`, `ui.waypoint` (dynamic reroute), `minigame.pump_operate`, `physics.water` (simple volume).
- **Notes:** Showcase of traffic sim. Gridlock must be *navigable by smart choices*, not scripted. `[TV-GEO]` Mirpur 10 circle geometry: roads in/out, footbridge, and metro station placement.

## M-006 — Photocopy Row (ফটোকপির সারি)
- **Type/Chapter:** main / CHAP-04. **Area:** AREA-AGA. **Characters:** CH-001, CH-002, CH-006, CH-022, CH-A05 (petitioners).
- **Time/Weather:** 10:00–15:00 (office hours), hot, sunny; metro commute. **Start:** L-035 (Kamal Chacha's colony flat) by phone/meet.
- **Synopsis:** Kamal Chacha coaches Nila and Imran on how files really move: photocopy shops, token queues, stamps, tea for the peon. Disguised as petitioners, they enter a *fictional* DUWW service day at Jol Bhaban (L-030) and slip into the Records Annex (L-031) to photograph the ledger index. They run into Engr. Reza — who is both complicit and scared.
- **Stages:**
  1. `goto` L-034 (photocopy row): buy forms/stamps (collect), learn the "token and queue" mechanic.
  2. `infiltrate` L-030: social stealth (queue, small talk, peon favours; no weapons). Disguise: office attire, folder.
  3. `operate` L-031: photograph index pages (timed; avoid supervisor patrol).
  4. `talk` Reza (CH-022) — cutscene + `choice`: trust Reza (he promises help; later betrays) / confront publicly / leave him be. Also `choice`: protect Kamal Chacha's identity or let him sign as witness.
  5. `evade`: exit via crowd, queue plaza, then metro (L-033) boarding.
- **Fail:** `DETECTED` (restart stage; supervisor alert levels 1–3), `TIME_OUT` (office closes).
- **Rewards:** ৳500; Standing AGA +10; unlock metro travel; item ITEM-002 (index photos); flags `FLAG_REZA_TRUSTED`, `FLAG_KAMAL_PROTECTED`, `FLAG_M006_DONE`.
- **Systems needed:** `stealth` (social/disguise variant, suspicion meter), `npc.crowd` (queue AI), `npc.schedule` (office hours; patrol routes), `npc.dialogue`, `ui.dialogue`, `minigame.photograph`, `traffic.ai` (arrival), metro travel (`transit.metro`: station, fare gate, train NPC flow), `audio.ambient`, `cutscene`.
- **Notes:** Satire must target *a fictional agency*, not real ministries; avoid on-screen real office names/logos. `[TV-GEO]` Agargaon offices cluster, metro station position, Sher-e-Bangla Nagar boulevards; building exteriors are composite/fictional.

## M-007 — Taltola Tonic (তালতলা)
- **Type/Chapter:** main / CHAP-05. **Area:** AREA-AGA (market). **Characters:** CH-001, CH-011 (Bulbuli), CH-021 (cameo), PKS courier (unnamed archetype "Courier").
- **Time/Weather:** 16:30–18:30; sky darkens, **light rain begins** mid-mission. **Start:** L-032 (Agargaon Taltola market).
- **Synopsis:** The courier carries copies of the ledger pages to SNG. Nila tails him through the market's stalls: fish, vegetables, poultry-type vendors, awnings. Bulbuli and market regulars can help (hide, point, block) if Standing allows. When spotted, the courier flees; chase on foot; rain makes alleys slippery.
- **Stages:**
  1. `goto` L-032; `talk` to Bulbuli (information for fair prices).
  2. `tail` Courier (distance 8–25 m; avoid line-of-sight in crowd).
  3. `chase` (foot): vault crates, push through awnings; market NPC reactions; 3 shortcut options.
  4. `choice`: take pages by force (heat +, collateral) / by persuasion (Standing AGA ≥ 20) / let him go and follow to depot (tracking branch → leads to M-008 start).
- **Fail:** `TARGET_LOST` (soft: pages lost; M-008 begins from alternative lead), `COLLATERAL`, `DETECTED`.
- **Rewards:** ৳400; Standing AGA +5; item ITEM-003 (copy of pages) or lead `FLAG_DEPOT_LEAD`; `FLAG_M007_DONE`.
- **Systems needed:** `ai.follow_tail`, `traversal.onfoot_chase` (vault/mantle, crowd weaving), `npc.crowd` (high density), `npc.schedule` (market hours), `npc.bark`, `weather.rain` (onset), `physics.slippery_surface`, `destruction.light` (crates, awnings), `audio.ambient`.
- **Notes:** Performance risk: high crowd density in covered area. `[TV-GEO]` Taltola market layout and typical goods; verify the real name/location spelling and whether it is a kitchen-market or primarily a different type.

## M-008 — Pillar Run (পিলার রান)
- **Type/Chapter:** main / CHAP-06. **Area:** AREA-CORR (Mirpur Road metro-pillar stretch). **Characters:** CH-001, CH-002, CH-010, CH-021 (voice), CH-008 (optional ally).
- **Time/Weather:** 22:00–01:00, night, drizzle; light traffic with trucks (night truck-entry rules `[TV-GEO]`). **Start:** L-043 (SNG's fictional "Apon Pump & Power" depot).
- **Synopsis:** SNG moves rented pumps out of the city to resell before monsoon season. Pumps = leverage: if they leave, the neighbourhood drowns. Nila and Imran shadow the convoy of three trucks along the metro-pillar corridor, then use the rickshaw-van network (Mohollar Dol) to funnel the trucks into a blocked underpass. Rubi (CH-021) coordinates by phone.
- **Stages:**
  1. `tail` convoy (vehicle): maintain 40–120 m; avoid lights & cameras.
  2. `choice`: sabotage by (a) deflating tyres / (b) community blockade / (c) call Inspector Tanvir with evidence (if `FLAG_SHOWED_POLICE`).
  3. `drive/defend`: set up blockade with rickshaw vans at L-045; hold for 3 min against PKS reinforcements (non-lethal tactics: push, bluff, crowd).
  4. `choice`: **Redirect pumps** to neighbourhood (`FLAG_PUMPS_REDIRECTED`) vs. **Disable pumps** (permanent loss for both sides; fewer pumps in M-009).
- **Fail:** `TARGET_LOST`, `DETECTED` (convoy speeds up → chase variant), `PLAYER_DOWN`.
- **Rewards:** ৳700; Standing CORR +10, PAL/MIR10 +5 (if redirected); unlock night mobility bonus; `FLAG_M008_DONE`.
- **Systems needed:** `vehicle.rickshaw`, `vehicle.van`, `vehicle.truck` (AI convoy), `vehicle.cng`, `ai.follow_tail` (vehicle), `traffic.ai` (night), `weather.rain` (drizzle), `time.tod` (night), `pks.heat`, `police.heat`, `npc.dialogue` (phone), `physics.vehicle_collision` (light), `destruction.light` (barriers), `minigame.blockade_setup`, `audio.ambient`.
- **Notes:** Elevated rail pillars create linear, rainy, reflective environment: strong visual set piece. `[TV-GEO]` current alignment of the metro line along Mirpur Road/Begum Rokeya Sarani; use fictional depot location. Avoid depicting actual metro-operator branding; use fictional livery if trains appear.

## M-009 — Flood Tide (জোয়ার)
- **Type/Chapter:** main / CHAP-08. **Area:** all four. **Characters:** all allies; CH-009 (coordinator), CH-012, CH-003, CH-004 (conditional), CH-021 (conditional defect).
- **Time/Weather:** 15:00–23:00, **cloudburst** (forced `water_level` 3 in low zones), evening blackout. **Start:** radio advisory (RAD-003) + phone call.
- **Synopsis:** The cloudburst arrives. SNG's "relief pumps" are insufficient or sabotaged; the neighbourhood must self-organise. Dr. Farzana turns the clinic into a command point. Nila assigns teams (Moholla Standing determines which allies show up). Imran leads rooftop evacuation routes; Nila drives/organises rickshaw-vans & CNGs along passable roads.
- **Stages (modular "sites"; player picks order):**
  1. **Site A — Clinic power:** restore generator (Shaheen) at L-024.
  2. **Site B — Pallabi lane:** run pumps (from M-008 outcome) at L-006.
  3. **Site C — Mirpur 11 bazaar:** move stock/people to upper floors (L-020).
  4. **Site D — Mirpur 10 circle:** unblock drains by hand-chain with volunteers (L-010).
  5. `escort` elderly neighbours and kids by rickshaw-van/rooftop.
- **Timer:** global "night falls" and water-level curve; each site has rising `risk` meter. Cannot save all — prioritisation choice matters (`FLAG_PRIORITY_{CLINIC|BAZAAR|LANE}`).
- **Fail:** `ALLY_DOWN` avoided; failure = site lost (consequences in epilogue). Mission fails only if clinic power AND all escorts lost.
- **Rewards:** ৳0 (story) or neighbourhood gifts; Standing +15 in all areas, relative to sites saved; unlock `FLAG_M009_DONE`, PKS defectors, helpers for M-010.
- **Systems needed:** `weather.rain` (heavy), `weather.waterlogging` (dynamic level 0–3, nav changes), `physics.water` (volumes; wading, buoyancy for objects), `power.loadshedding`, `vehicle.rickshaw` (wading), `vehicle.van`, `vehicle.cng`, `npc.crowd` (evacuation), `npc.schedule` (shelter behaviour), `npc.dialogue`, `traversal.rooftop`, `minigame.pump_operate`, `minigame.hand_chain`, `ui.waypoint` (multi-site), `audio.ambient`, `cutscene`, `mission.scripting` (parallel sites), `save.checkpoint` (per site).
- **Notes:** Biggest systems mission. Treat flooding with empathy; no scoring from casualties. `[TV-GEO]` flood-prone zones are fictionalised composites; do not mark real streets as "worst flooded".

## M-010 — Open the Ledger (খাতা খোলা)
- **Type/Chapter:** main / CHAP-09. **Area:** AREA-MIR10 → AREA-PAL → AREA-AGA. **Characters:** CH-001, CH-002, CH-005, CH-007, CH-020, CH-021, CH-022 (conditional), CH-003.
- **Time/Weather:** 21:00–02:00, residual rain, **citywide blackout in the area** (forced). **Start:** L-015 (Radio Jhilmil studio).
- **Synopsis:** After the flood, public opinion is split: SNG's PR (Tahmina Roy) says "natural disaster". Ayu offers airtime. SNG/PKS cut power to the studio mid-broadcast. The crew must get the ledger photos (Mitu's originals + index) to the relay mast on a Pallabi rooftop (L-009) and hold the transmitter up while the neighbourhood amplifies the broadcast by speakers, phones, and tea-stall TVs. Zubayer meets them (non-violent confrontation) on the mast building's stairwell/rooftop.
- **Stages:**
  1. `defend` studio (stairwell) for 2 min while Ayu goes live; power cut.
  2. `traverse`/`drive` to L-009 relay mast: Imran leads rooftop route; Nila drives decoy.
  3. `operate` mast (L-009): restore link (timed minigame), `defend` while `broadcast` 3 min.
  4. `talk` — confrontation with Zubayer (choice affects ending).
  5. `choice`: **broadcast full names** vs. **redacted**; **protect Reza** vs. **expose**.
  6. Epilogue cutscene by ending (END-A…D).
- **Fail:** `PLAYER_DOWN`, `TIME_OUT` (broadcast window lost → partial ending), `ALLY_DOWN` (Ayu/Mitu safety checks—retry stage).
- **Rewards:** Ending-based; unlock free-roam epilogue; `FLAG_M010_DONE`, `FLAG_RADIO_FULL_BROADCAST`.
- **Systems needed:** `traversal.rooftop`, `vehicle.cng`, `vehicle.rickshaw`, `ai.follow_tail`, `police.heat` (Tanvir arrives if `FLAG_SHOWED_POLICE`), `pks.heat`, `power.loadshedding` (forced blackout), `weather.rain` (residual), `audio.radio` (live broadcast mix), `npc.crowd` (amplifier crowds), `npc.dialogue`, `cutscene`, `minigame.antenna_align`, `mission.scripting` (multi-branch), `save.checkpoint`.
- **Notes:** Non-shootout climax: a "mobility + community + voice" finale. `[TV-LANG]` broadcast script must be written by native-speaker writer.

---

## Cross-mission dependency map
```
M-001 → M-002 → M-003 → M-004 → M-005 → M-006 → M-007 → M-008 → (M-011…M-014 placeholders) → M-009 → M-010 → (M-015/16)
```
Side content (SA-xxx) unlocks progressively; see `docs/missions/02-side-activities.md`.

## Mission data stubs (for the framework, one per mission)
```yaml
- { id: M-001, chapter: CHAP-01, area: AREA-PAL,   prerequisites: { all: [ { flag: FLAG_NEW_GAME } ] },     rewards: { cash_bdt: 600, flags_set: [FLAG_M001_DONE] } }
- { id: M-002, chapter: CHAP-02, area: AREA-MIR11, prerequisites: { all: [ { flag: FLAG_M001_DONE } ] },    rewards: { cash_bdt: 300, flags_set: [FLAG_M002_DONE] } }
- { id: M-003, chapter: CHAP-02, area: AREA-MIR11, prerequisites: { all: [ { flag: FLAG_M002_DONE } ] },    rewards: { flags_set: [FLAG_M003_DONE] } }
- { id: M-004, chapter: CHAP-03, area: AREA-MIR10, prerequisites: { all: [ { flag: FLAG_M003_DONE } ] },    rewards: { flags_set: [FLAG_M004_DONE] } }
- { id: M-005, chapter: CHAP-03, area: AREA-MIR10, prerequisites: { all: [ { flag: FLAG_M004_DONE } ] },    rewards: { cash_bdt: 800, flags_set: [FLAG_M005_DONE] } }
- { id: M-006, chapter: CHAP-04, area: AREA-AGA,   prerequisites: { all: [ { flag: FLAG_M005_DONE } ] },    rewards: { cash_bdt: 500, flags_set: [FLAG_M006_DONE] } }
- { id: M-007, chapter: CHAP-05, area: AREA-AGA,   prerequisites: { all: [ { flag: FLAG_M006_DONE } ] },    rewards: { cash_bdt: 400, flags_set: [FLAG_M007_DONE] } }
- { id: M-008, chapter: CHAP-06, area: AREA-CORR,  prerequisites: { all: [ { flag: FLAG_M007_DONE } ] },    rewards: { cash_bdt: 700, flags_set: [FLAG_M008_DONE] } }
- { id: M-009, chapter: CHAP-08, area: AREA-MIR10, prerequisites: { all: [ { flag: FLAG_M008_DONE } ] },    rewards: { flags_set: [FLAG_M009_DONE] } }   # note: placeholders M-011..14 may gate this later
- { id: M-010, chapter: CHAP-09, area: AREA-MIR10, prerequisites: { all: [ { flag: FLAG_M009_DONE } ] },    rewards: { flags_set: [FLAG_M010_DONE] } }
```

## Systems-needed rollup (for engineers)
| System | Missions | Priority |
|--------|----------|----------|
| Traffic AI (dense, dynamic closures) | M-001, M-005, M-008 | Critical |
| Vehicles: CNG, rickshaw, van, truck(AI), bicycle | M-001, M-005, M-008, M-009, M-010 | Critical |
| Crowd/NPC schedule & dialogue | all | Critical |
| Load-shedding / power state | M-002, M-003, M-004, M-009, M-010 | High |
| Weather + waterlogging + water physics | M-005, M-007, M-008, M-009, M-010 | High |
| Rooftop traversal | M-003, M-009, M-010 | High |
| Stealth (social + physical) | M-002, M-003, M-006 | Medium |
| Tail/follow AI (foot + vehicle) | M-007, M-008, M-010 | High |
| Police/PKS heat | M-001…M-010 | Medium |
| Metro transit (station/gates/NPC flow) | M-006 (and ambient) | Medium |
| Minigames (bargain, stamp, pump, photograph, antenna, blockade) | various | Medium |
| Radio/audio systems | M-001, M-004, M-009, M-010 | Medium |
| Cutscene/dialogue tooling | all | Critical |
