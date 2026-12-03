# 00 — Mission Framework

Engine-agnostic. No engine is assumed (Chief Architect decision pending; see Open Questions). Data is described in **YAML** (authoring) with an equivalent **JSON Schema** (validation/runtime).

## 1. Mission types
| Type | Code | Description | Typical systems |
|------|------|-------------|-----------------|
| Main | `main` | Story-critical, gated by chapters | Scripting, cutscenes, checkpoints |
| Sub-mission | `sub` | Story-adjacent optional, character-driven | Dialogue, light scripting |
| Side activity | `side` | Repeatable/systemic activities | Activity manager, score/rewards |
| World event | `event` | Ambient/scheduled city events | World-state, spawner |
| Contract/gig | `gig` | Procedural delivery/fare jobs | Job generator, economy |

## 2. Objective types (building blocks)
| Objective | Code | Parameters |
|-----------|------|------------|
| Go to | `goto` | target (location/volume), vehicle_req? |
| Drive/ride to | `drive` | vehicle class, route hints, time limit |
| Deliver | `deliver` | item, from, to, condition (e.g., keep dry) |
| Follow/tail | `tail` | target actor, max_distance, min_distance (stay undetected) |
| Escort | `escort` | actor, destination, health/fear |
| Chase | `chase` | target, mode (foot/vehicle), catch/lose conditions |
| Evade | `evade` | pursuer group, safe zone, duration |
| Stealth/Infiltrate | `infiltrate` | area, detection rules, disguise |
| Talk/Social | `talk` | dialogue tree id, skill checks |
| Collect | `collect` | item set, count, area |
| Defend/Protect | `defend` | target, waves/timers |
| Repair/Operate | `operate` | interactable id, minigame id |
| Wait/Time | `wait` | duration, condition |
| Traverse | `traverse` | rooftop/route, jump checks |
| Broadcast | `broadcast` | transmitter id, hold duration |
| Choice | `choice` | options, flag effects |

## 3. Mission structure
```
Mission
 ├─ metadata (id, title, type, chapter, area, characters, tags)
 ├─ prerequisites (flags, standing, time/weather)
 ├─ world_state (forced/allowed weather, power, time)
 ├─ systems_needed (list; informational for planning)
 ├─ stages[]
 │    ├─ stage id, title, description
 │    ├─ objectives[] (all/any/sequence)
 │    ├─ triggers[] (on_enter/on_complete/on_fail/timer)
 │    ├─ checkpoint (bool)
 │    └─ fail_conditions[]
 ├─ branches / choices[]
 ├─ rewards (cash, standing, items, unlocks, flags)
 ├─ fail_states
 └─ replay (allowed, mode: "flashback" or "retry")
```

## 4. Triggers
- **Spatial:** `enter_volume`, `exit_volume`, `proximity(actor, radius)`.
- **State:** `flag_set`, `var_compare`, `time_between`, `weather_is`, `power_state_is`.
- **Event:** `actor_died`, `item_delivered`, `dialogue_finished`, `vehicle_entered`, `wanted_level_reached`.
- **Timer:** `after(seconds)`, `real_time_window` (avoid for main-story).
- **Mission start triggers:** `phone_call`, `walk_into_marker`, `npc_interaction`, `auto_on_flag`.

## 5. Fail states
| Code | Condition | Default response |
|------|-----------|------------------|
| `PLAYER_DOWN` | Player incapacitated | Retry from last checkpoint, keep dropped-off progress |
| `TARGET_LOST` | Tail/chase target escaped | Soft retry or fallback branch |
| `ITEM_DAMAGED` | Fragile item (e.g., wet ledger) condition < threshold | Reduced reward / retry stage |
| `DETECTED` | Stealth failed | Switch to evade stage or restart stage |
| `TIME_OUT` | Time limit expired | Soft fail with consequence (dialogue/standing) |
| `ALLY_DOWN` | Escort/ally lost | Retry stage (main path avoids permanent death) |
| `COLLATERAL` | Excessive collateral/injury to civilians | Standing penalty, optional fail on tutorials |
| `ABANDON` | Player leaves area >N seconds | Warning, then reset stage |
Principle: **soft fails before hard fails**; checkpoint at stage start.

## 6. Rewards and economy
- **Cash:** BDT (৳) in-game currency; values are **design placeholders**, balance later `[TV-GEO: real-world price realism]`.
- **Moholla Standing:** per-area 0–100 (`VAR_STANDING_<AREA>`); thresholds unlock content (helpers, discounts).
- **Items:** story items, vehicle parts, cosmetics (rickshaw art decals).
- **Unlocks:** abilities, vehicles, safehouses, fast-travel nodes (rickshaw stand network).
- **Flags/variables:** persistent consequences.
- Bonus objectives (optional): "no collateral", "under time", "keep ledger dry", "no PKS alerted".

## 7. Difficulty
| Setting | Effects |
|---------|---------|
| Relaxed | Generous timers, auto-nav hints, forgiving stealth |
| Standard | Default |
| Hustler | Tight timers, fewer hints, harder traffic AI, stronger consequences |
Difficulty tags per mission: `difficulty_rating` 1–5 (design intent) and `skill_tags` (driving, stealth, social, navigation, traversal).

## 8. Wanted / heat model (proposal)
Rather than a single "wanted" star meter:
- `heat_police` (0–5): Metro Patrol attention; decays when out-of-sight; evidence-based (witnesses, cameras `[TV-GEO: CCTV density]`).
- `heat_pks` (0–5): PKS street awareness; spreads via NPC gossip network; affected by Standing.
- Heat sources: collateral, trespass, fights, speeding with witnesses.
- Reduction: change vehicle/clothes, go to safehouse, pay fines (small), tea-stall gossip, wait.

## 9. Data schema (YAML)
```yaml
# mission.schema.example.yaml — authoring format
schema_version: "0.1"
id: M-000
title:
  en: "Sample Mission"
  bn: "নমুনা মিশন"
type: main            # main | sub | side | event | gig
chapter: CHAP-01
area: AREA-PAL        # AREA-PAL | AREA-MIR10 | AREA-MIR11 | AREA-AGA | AREA-CORR
characters: [CH-001]
tags: [tutorial, driving]
difficulty_rating: 1  # 1-5
skill_tags: [driving, navigation]
prerequisites:
  all:
    - { flag: FLAG_NEW_GAME }
    - { standing: { area: AREA-PAL, gte: 0 } }
world_state:
  time_of_day: { from: "06:00", to: "09:00", mode: forced }   # forced | allowed
  weather: { allowed: [clear, overcast], mode: allowed }
  power_state: { AREA-PAL: on }
  traffic_density: heavy
start:
  trigger: walk_into_marker
  location: L-001
systems_needed: [vehicle.cng, traffic.ai, npc.pedestrian, ui.waypoint, audio.radio]
stages:
  - id: S1
    title: { en: "Pick up the CNG" }
    checkpoint: true
    objectives:
      mode: sequence            # sequence | all | any
      items:
        - { id: O1, type: goto, target: L-001, text: { en: "Go to the garage" } }
        - { id: O2, type: drive, vehicle: cng, target: L-010, time_limit_s: 420,
            text: { en: "Deliver the part to Mirpur 10" } }
    triggers:
      - { on: objective_complete, ref: O2, do: [ { set_flag: FLAG_M000_S1 } ] }
    fail_conditions:
      - { type: TIME_OUT, after_s: 420, result: soft_fail, effect: { reward_mult: 0.5 } }
choices: []
rewards:
  cash_bdt: 500
  standing: [ { area: AREA-PAL, delta: 5 } ]
  items: []
  unlocks: [ mechanic.fare_system ]
  flags_set: [ FLAG_M000_DONE ]
replay: { allowed: true, mode: flashback }
localization_keys: { prefix: "m000" }
notes: "Design notes for engineers (not shipped)."
```

### 9.1 JSON Schema (condensed, draft 2020-12)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "dow/mission.schema.json",
  "type": "object",
  "required": ["schema_version", "id", "title", "type", "chapter", "area", "stages", "rewards"],
  "properties": {
    "schema_version": { "type": "string" },
    "id": { "type": "string", "pattern": "^(M|SM|SA|NE)-[0-9]{3}$" },
    "title": { "$ref": "#/$defs/i18n" },
    "type": { "enum": ["main", "sub", "side", "event", "gig"] },
    "chapter": { "type": "string", "pattern": "^CHAP-[0-9]{2}$" },
    "area": { "type": "string", "pattern": "^AREA-[A-Z0-9]+$" },
    "characters": { "type": "array", "items": { "type": "string", "pattern": "^CH-[A-Z0-9]+$" } },
    "tags": { "type": "array", "items": { "type": "string" } },
    "difficulty_rating": { "type": "integer", "minimum": 1, "maximum": 5 },
    "skill_tags": { "type": "array", "items": { "type": "string" } },
    "prerequisites": { "$ref": "#/$defs/condition" },
    "world_state": { "type": "object" },
    "start": { "type": "object", "required": ["trigger"], "properties": { "trigger": { "type": "string" }, "location": { "type": "string", "pattern": "^L-[0-9]{3}$" } } },
    "systems_needed": { "type": "array", "items": { "type": "string" } },
    "stages": { "type": "array", "minItems": 1, "items": { "$ref": "#/$defs/stage" } },
    "choices": { "type": "array" },
    "rewards": { "$ref": "#/$defs/rewards" },
    "replay": { "type": "object" },
    "notes": { "type": "string" }
  },
  "$defs": {
    "i18n": { "type": "object", "required": ["en"], "properties": { "en": { "type": "string" }, "bn": { "type": "string" } } },
    "condition": { "type": "object" },
    "stage": {
      "type": "object",
      "required": ["id", "objectives"],
      "properties": {
        "id": { "type": "string" },
        "title": { "$ref": "#/$defs/i18n" },
        "checkpoint": { "type": "boolean" },
        "objectives": {
          "type": "object",
          "required": ["mode", "items"],
          "properties": {
            "mode": { "enum": ["sequence", "all", "any"] },
            "items": { "type": "array", "items": { "$ref": "#/$defs/objective" } }
          }
        },
        "triggers": { "type": "array" },
        "fail_conditions": { "type": "array" }
      }
    },
    "objective": {
      "type": "object",
      "required": ["id", "type"],
      "properties": {
        "id": { "type": "string" },
        "type": { "enum": ["goto","drive","deliver","tail","escort","chase","evade","infiltrate","talk","collect","defend","operate","wait","traverse","broadcast","choice"] },
        "text": { "$ref": "#/$defs/i18n" }
      }
    },
    "rewards": {
      "type": "object",
      "properties": {
        "cash_bdt": { "type": "integer" },
        "standing": { "type": "array" },
        "items": { "type": "array", "items": { "type": "string" } },
        "unlocks": { "type": "array", "items": { "type": "string" } },
        "flags_set": { "type": "array", "items": { "type": "string" } }
      }
    }
  }
}
```

## 10. Character and location data (companion schemas, short form)
```yaml
# character
id: CH-003
name: { en: "Rahela Khatun (Rahela Apa)", bn: "রহেলা খাতুন (রহেলা আপা)" }
faction: FAC-MD
home_area: AREA-MIR10
schedule:
  - { from: "05:30", to: "22:00", location: L-011, activity: run_tea_stall }
barks_set: bark.rahela
voice: { language: bn, accents: [dhaka], vo_bank: vo_ch003 }
```
```yaml
# location
id: L-011
name: { en: "Apa'r Cha (tea stall)", bn: "আপার চা" }
area: AREA-MIR10
type: tea_stall              # type taxonomy in docs/missions/03-neighbourhood-activities.md
real_world_basis: "type only (generic neighbourhood tea stall)"
geo: { frame: DOW_LOCAL, x: null, y: null, z: null, lat: null, lon: null, verified: false }
verified: "TO VERIFY with DOW Geo Researcher"
```
**Coordinates:** use the Chief Architect's map frame. Until defined, `geo.frame` is `DOW_LOCAL` and values are `null`; `lat/lon` (WGS84) optional for reference. `verified` boolean must be true before level lock.

## 11. Naming/versioning rules
- IDs immutable; titles may change. `schema_version` bumped on breaking change.
- Mission files: directory `data/missions/` (suggested; Chief Architect to confirm). Authoring example `data/missions/M-001.yaml`. If runtime JSON is accepted, those files use the same directory. Localisation keys `m001.s1.o1.text`.
- Flags: `FLAG_<MISSIONID>_<EVENT>`; vars: `VAR_<NAME>`.

## 12. Systems taxonomy (used in "Systems needed")
`vehicle.rickshaw`, `vehicle.cng`, `vehicle.bicycle`, `vehicle.motorbike`, `vehicle.van`, `vehicle.bus`, `vehicle.truck`, `traffic.ai`, `traffic.signals_and_gestures`, `npc.crowd`, `npc.schedule`, `npc.dialogue`, `npc.bark`, `police.heat`, `pks.heat`, `weather.rain`, `weather.waterlogging`, `time.tod`, `power.loadshedding`, `stealth`, `traversal.rooftop`, `traversal.onfoot_chase`, `economy.fare`, `ui.waypoint`, `ui.dialogue`, `audio.radio`, `audio.ambient`, `cutscene`, `physics.water`, `destruction.light`, `ai.follow_tail`, `save.checkpoint`, `mission.scripting`, `minigame.*`.

## 13. Open questions for the framework
1. Engine/runtime scripting language (affects trigger/action schema binding).
2. Is mission data loaded from YAML at build time into binary, or JSON at runtime?
3. Map coordinate frame, origin, scale (metres), and tile/streaming approach.
4. Save-system format for flags/vars.
5. Localisation pipeline and Bangla text-shaping support.
