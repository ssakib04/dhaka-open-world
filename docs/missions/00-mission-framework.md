# 00 — Mission Framework

Godot 4.7.x is the engine (ADR-001, Owner-approved pending spike S-0, architecture commit `57b2845`). These files do not depend on Godot types. `libs/dow_mission` (C++20, no `godot` headers) reads the JSON and exposes `IMissionHost`. `game/modules/mission` is the GDScript adapter and is not part of this change. Mission data must not spawn nodes. Scripted people and vehicles are requests through `INpc` / `IVehicleFactory` with `scripted=true` (INTEGRATION_GUIDELINES §4).

No mission schema is committed under `data/schemas/` on that architecture commit. The JSON Schema in §9 is the one `data/missions/` uses until the Architect adds `data/schemas/mission.v0.schema.json`. Global file rules that *are* already stated: UTF-8 JSON, `schema_version` semver, `generator` `{tool, version, git_sha}`, 2-space indent, sorted keys (INTEGRATION_GUIDELINES §2, `docs/architecture/coding-standards.md`).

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

## 9. Data schema (JSON)

Authoring format is JSON, not YAML. The Milestone 2 files under `data/missions/` are the worked example (`m-004.json`, `sa-002.json`, `sa-008.json`). A mission object has the fields in §9.1. Keys are sorted at every level when written to disk. `schema_version` is semver (`0.1.0`). `generator.git_sha` on those files is the architecture commit this data was aligned to, not a content hash of the mission file.

Content ids (`M-###`, `SA-###`, `CH-###`, `L-###`, `FLAG_*`) stay strings in this schema. Sim entities created at runtime get a `DowId` (`uint64`) from the factory that spawns them. This data does not invent those integers. Positions are location ids. ENU metres (ADR-007) are filled only after the Geo Researcher publishes the Mirpur 10 anchor; until then coordinates are omitted rather than guessed.

### 9.1 JSON Schema (condensed, draft 2020-12)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "dow/mission.schema.json",
  "type": "object",
  "required": ["schema_version", "generator", "id", "title", "type", "chapter", "area", "stages", "rewards"],
  "properties": {
    "schema_version": { "type": "string", "pattern": "^[0-9]+\\.[0-9]+\\.[0-9]+$" },
    "generator": {
      "type": "object",
      "required": ["tool", "version", "git_sha"],
      "properties": {
        "tool": { "type": "string" },
        "version": { "type": "string" },
        "git_sha": { "type": "string" }
      }
    },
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

## 10. Character and location data (companion notes, not a separate schema yet)

Characters and locations are ids inside mission files. A later Architect schema can split them. Until then they are not separate JSON types. Sketch, for the Geo Researcher and NPC owner:

```json
{
  "home_area": "AREA-MIR10",
  "id": "CH-003",
  "name": { "bn": "রহেলা খাতুন (রহেলা আপা)", "en": "Rahela Khatun (Rahela Apa)" },
  "schedule": [{ "activity": "run_tea_stall", "from": "05:30", "location": "L-011", "to": "22:00" }]
}
```

```json
{
  "area": "AREA-MIR10",
  "id": "L-011",
  "name": { "bn": "আপার চা", "en": "Apa'r Cha (tea stall)" },
  "real_landmark": false,
  "type": "tea_stall",
  "verified": false
}
```

`type` values are listed in `docs/missions/03-neighbourhood-activities.md`. `Apa'r Cha` is fictional. The Mirpur 10 circle (`L-010`) is a real landmark and may be named once verified.

**Coordinates (ADR-007, Proposed):** source CRS WGS84. World CRS is a local ENU tangent plane in metres, float64 in data and libs. Proposed origin: the Mirpur 10 roundabout; exact lat/lon is Geo deliverable G1, not set in this repo. Axes in data: X = East, Y = North, Z = Up. Godot is Y-up and −Z-forward; only `DowCoord` converts. The playable area stays inside 8192 m of the origin, so a double-precision Godot build is not used. Tiles are 256 m (`INTEGRATION_GUIDELINES.md` §3.2). Mission JSON omits `x/y/z` until that anchor exists. `verified` must be true before a location is treated as locked.

## 11. Naming and versioning
- Content ids are immutable. Titles may change. A breaking schema change bumps `schema_version` major and needs an Architect review once the schema lives in `data/schemas/`.
- Mission files: `data/missions/<id>.json`. Localisation key prefix is the id in lowercase (`m004.s1.o1.text`). No YAML files.
- Flags: `FLAG_<MISSIONID>_<EVENT>`. Vars: `VAR_<NAME>`.
- Runtime spawn ids are `DowId` values issued by Vehicle and NPC. Do not store engine node paths.

## 12. Systems taxonomy (used in "Systems needed")

Design tags, mapped onto the architecture modules. Milestone 2 may use only the tags named in `docs/missions/04-milestone-2-slice.md`.

| Tag family | Who implements it | Milestone 2 |
|---|---|---|
| `vehicle.cng` | Vehicle, `IVehicleFactory` class id `cng` | The one drivable type, proposed here |
| `vehicle.rickshaw`, `bicycle`, `motorbike`, `van`, `bus`, `truck` | Vehicle | Deferred |
| `traffic.ai`, `traffic.signals_and_gestures` | Traffic, `ITrafficQuery` | Ambient CNGs only, inside the budgets |
| `npc.*` | NPC, `INpc` / `ICrowdBudget` | Scripted cast inside the LOD caps |
| `ui.*`, `save.checkpoint`, `cutscene` | Gameplay | Save section via `IDowSaveParticipant` |
| `audio.*` | Audio, event bus | Listener only |
| `weather.rain`, `weather.waterlogging`, `power.loadshedding`, `physics.water`, `traversal.rooftop`, `transit` | later milestones | Not in the M2 slice |
| `mission.scripting` | `libs/dow_mission` | Engine-free stage machine |

Full tag list for the later arc: `vehicle.rickshaw`, `vehicle.cng`, `vehicle.bicycle`, `vehicle.motorbike`, `vehicle.van`, `vehicle.bus`, `vehicle.truck`, `traffic.ai`, `traffic.signals_and_gestures`, `npc.crowd`, `npc.schedule`, `npc.dialogue`, `npc.bark`, `police.heat`, `pks.heat`, `weather.rain`, `weather.waterlogging`, `time.tod`, `power.loadshedding`, `stealth`, `traversal.rooftop`, `traversal.onfoot_chase`, `economy.fare`, `ui.waypoint`, `ui.dialogue`, `audio.radio`, `audio.ambient`, `cutscene`, `physics.water`, `destruction.light`, `ai.follow_tail`, `save.checkpoint`, `mission.scripting`, `minigame.*`.

## 13. Questions the architecture docs settled, and what is still open

Answered from `feature/architecture` commit `57b2845` (status in those ADRs is Proposed unless noted):

1. **Engine.** Godot 4.7.x, native Metal on macOS, Forward+ or Mobile chosen at S-0. ADR-001 is accepted by the Owner pending that spike, not fully Accepted. Logic language for missions is C++20 in `libs/dow_mission`. GDScript in `game/modules/mission` is glue. UE5 is not the plan on this hardware (8 GB MacBook Air M2); it is only a later alternative if the Owner has ≥ 16 GB RAM or another PC.
2. **Data format.** JSON with JSON Schema draft 2020-12. Not YAML, and not a binary blob. Every file carries `schema_version` and `generator`.
3. **Data location.** `data/missions/`, owned by Story & Mission together with `libs/dow_mission/` and `game/modules/mission/`. `docs/missions/` is where these design notes live; the architecture ownership table names `docs/story/` and does not list `docs/missions/`.
4. **Coordinates and scale.** ADR-007 ENU metres, origin proposed at the Mirpur 10 roundabout, exact lat/lon still G1. Milestone 2 dense core is 0.5 km × 0.5 km around that circle, inside a streamed area of about 1 km² (ARCHITECTURE.md §6). Tile size 256 m. Godot single precision is enough at this size.
5. **Save container.** Gameplay owns `libs/dow_save` and `save.v0.schema.json` (INTEGRATION_GUIDELINES §3.5): a JSON `SaveSlot` of versioned sections. Mission will be one section. No engine pointers. Positions in ENU float64.

Still open:

1. The mission section's payload (which flags and vars round-trip) needs a contract with Gameplay. Not written here, because that schema is theirs.
2. Bangla localisation pipeline, and proof that Godot 4.7 TextServer shapes conjuncts on the M2 Air and on the Windows export. No paid shaping service.
3. Exact Godot patch, Forward+ versus Mobile, and whether S-0 passes. If S-0 fails, ADR-001 re-opens and this data stays engine-free either way.
4. Whether `class_id` `cng` is the one Milestone 2 vehicle. Vehicle & Traffic has not published a spec. The slice proposes it.
5. `[TV-GEO]` positions, `[TV-LANG]` lines, and `[TV-LEGAL]` name clearance.
