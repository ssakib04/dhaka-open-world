# 03 — Narrative Progression and Gating

## 1. Chapter structure
| Chapter | Title | Act | Area unlocked | Missions | Key unlock |
|---------|-------|-----|---------------|----------|-----------|
| CHAP-01 | Bhor-er Bhara (Morning Fare) | I | Pallabi (AREA-PAL) | M-001 | CNG driving, fare system, map |
| CHAP-02 | Current Gelo (Power's Gone) | I | Mirpur 11 (AREA-MIR11) | M-002, M-003 | Rooftop traversal, Imran switch, load-shedding events |
| CHAP-03 | Adda | I | Mirpur 10 (AREA-MIR10) | M-004, M-005 | Adda system, Moholla Standing, safehouse (Rahela's stall) |
| CHAP-04 | Fotocopy | II | Agargaon (AREA-AGA) | M-006 | Metro corridor travel, queue/disguise mechanics |
| CHAP-05 | Taltola | II | Agargaon market | M-007 | On-foot chase systems, market crowd density |
| CHAP-06 | Pillar Run | II | Mirpur Rd corridor (AREA-CORR) | M-008 | Night/long-route pursuit, rickshaw-van blocking |
| CHAP-07 | Citywide placeholders | II | Next districts (TBD) | M-011…M-014 | Expansion hooks |
| CHAP-08 | Joar | III | All four areas | M-009 | Flood world state, community mobilisation |
| CHAP-09 | Khata Khola | III | Agargaon–Pallabi | M-010 | Finale |
| CHAP-10 | Epilogue | III | Free roam | Epilogue sequences | Ending-specific world state |

## 2. Gating rules
- **Milestone 2 exception:** the first playable build does not open this chain. It runs the compressed Mirpur 10 mission in `data/missions/m-004.json` from `FLAG_NEW_GAME`, inside a 0.5 km × 0.5 km core. Pallabi, Mirpur 11, Agargaon, and the metro corridor stay out of that build. See `docs/missions/04-milestone-2-slice.md`.
- **Hard gates (story flags), full arc:** next chapter's main mission requires previous chapter's `FLAG_Mxxx_DONE`.
- **Soft gates (open roam), full arc:** All four areas physically accessible after CHAP-03 (no invisible walls). Before then, "soft barriers": traffic closures, fiction-appropriate cordons (road repair, VIP movement — generic), and NPC advice ("Agargaon ekhon jaben na, shob offer-er gari").
- **Standing gates:** Some side content requires `VAR_STANDING_<area>` ≥ threshold. Example: Rahela's rebuilt stall (≥ 60).
- **Time gates:** Some missions are time-of-day/season locked (M-009 requires monsoon world-state; scheduled by story, not real time).
- **Economy gates:** Vehicle upgrades (CNG, rickshaw) in garage side-activity, not required for main path.

## 3. Pacing guide
- Act I ≈ 25% of main story; Act II ≈ 45%; Act III ≈ 30% (for the first-area slice; scale with expansion).
- Every main mission should have: 1 beat of humour, 1 beat of city texture (weather/power/crowd), 1 decision or consequence.
- Cooldown: after any high-intensity mission, the next unlocked content should be social/side.

## 4. Narrative events (NE) — scripted and systemic
| ID | Event | Trigger | Effect | Systems |
|----|-------|---------|--------|---------|
| NE-001 | Load-shedding block | Schedule per area, evenings; forced in M-002, M-010 | Lights off, generators on, shops candle-lit, crowd thins, stealth easier | Power-state per area, lighting, audio, NPC schedules |
| NE-002 | Monsoon waterlogging | Weather system, forced in M-009 | Road graph changes, rickshaw wading, low-lying lanes blocked, vendor shift | Weather, `IWorldQuery` / RoadGraph, Godot navigation near the player, water volumes. Not in Milestone 2. |
| NE-003 | VIP movement road closure | Random daytime | Roads closed; huge jam; NPCs complain | Traffic, police, dynamic closures (generic; no real persons) |
| NE-004 | Chand Raat market surge | Seasonal (festival calendar) | Dense crowd, henna stalls, music `[TV-LANG]` | Crowd density, ambient audio, time-of-year |
| NE-005 | Pohela Boishakh morning | Seasonal | Processions, panta-ilish culture `[TV-LANG]`, face-paint, fairs | Crowd, ambient props, outfit variants |
| NE-006 | Cricket night | Match schedule (fictional match) | Streets erupt; TV crowds in tea stalls; traffic honks | Ambient audio, NPC gathering, tea-stall TV |
| NE-007 | Sakrain / winter kite day | Winter, afternoons | Sky filled with kites; rooftop gatherings | Sky props, rooftop NPCs, SA-004 |
| NE-008 | Friday Jumu'ah traffic | Fridays around midday | Road spill-over at mosques, then quiet roads | Traffic density, NPC pathing, audio (azan) |
| NE-009 | Gas queue | Random | Queues at CNG station; fare changes | Economy, queue AI |
| NE-010 | Metro disruption | Random | Crowd diverts to road; rickshaw demand up | Metro NPC flow, traffic |
| NE-011 | Dust/heat haze | Dry season | Visibility reduced; masks; vendor sprinklers | Weather VFX |
| NE-012 | Pitha festival day | Winter | Street stalls, family gatherings | Props, vendors |
| NE-013 | Eid-ul-Adha cattle-market roads | Seasonal | Cattle transport, temporary markets, traffic | Vehicles, props `[TV-LANG]` (handle with respect) |
| NE-014 | Coaching-centre rush | Weekday afternoons | Student crowds near coaching clusters | Crowd flows |

## 5. Consequence and persistence rules
- All main missions write flags to the save (`flags`, `vars`).
- World-state variables per area: `power_state`, `water_level` (0–3), `crowd_profile`, `police_pressure`, `PKS_influence`.
- Reputation (Standing) shifts due to: helping (+), cheating fares (–), collateral damage (–), bribery (–), kindness at tea stalls (+).

## 6. Fail / retry philosophy
- Missions checkpoint at beat boundaries; no replay of long driving legs on failure.
- "Soft fail" outcomes preferred (late delivery reduces reward + changes dialogue) over hard fail unless the fiction demands (death of key NPC avoided in main path).
