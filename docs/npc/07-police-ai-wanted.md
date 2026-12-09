# 07 — Police AI and wanted-level ladder (Godot-aligned)

**Status:** Draft v0.3 (Architect rulings folded in). Tags: **[A]** Architect docs, **[Architect ruling]**, **[P]** still-unconfirmed proposal, **[Q]** still open.

## 1. What this is

A **gameplay pressure loop**: the city reacts when the player causes public harm, and the player can hide, wait, or submit. Not a simulation of any real force, not a tactical shooter about beating the police. Officers are another role set in `dow_npc_logic` on the same tiers, navigation and perception.

## 2. Where it lives

**[Architect ruling 7]** Police is an **NPC archetype under `game/modules/npc` for M2**, with its own module only if scope grows. Gameplay owns the world clock (`IWorldClock`, time of day only in M2) and player state (`IPlayerState`), both read-only, with headers defined by the Architect in `libs/dow_core`. Gameplay "must not contain world/AI logic" [A], so wanted/police *AI* stays in `dow_npc_logic`.

Implications [P, consistent with the ruling]:
- Logic lives in `libs/dow_npc_logic` (a `police` area inside the lib is fine; it is not a separate owned path). Presentation and archetype data live under `game/modules/npc` and `game/assets/characters`. The adapter is `extensions/npc`.
- **M2:** junction-duty / light patrol as a police **archetype** (Animated/Full near the player, Statistical/Lite far away) is in scope under `game/modules/npc`. Officers use the same four ADR-006 tiers and the same caps (at most 8 Full, at most 60 Animated, at most 400 Lite/Statistical, 460 pedestrians in total).
- **The full wanted ladder, backup/roadblock requests, and detention flow remain post-M2** (milestone N6) unless Gameplay/GTA-1 pulls them forward. Nothing in the ruling required the ladder itself in M2.

## 3. Depiction principles (unchanged from v1, non-glorifying)

1. **Gameplay, not endorsement.** Heat, search and detention are rules; officers are neither action heroes nor target gallery.
2. **Real-world branding.** The Owner allows real Dhaka brands and landmarks [A: ADR-009]. That does not change this design's depiction stance. Real force names, specific unit insignia and real tactical manuals are **not** used by default; whether any real uniform/insignia is wanted needs GTA-1/Geo (depiction notes, Geo G8 [A: R10]) and a sensitivity review [Q].
3. **Detention first.** The default success outcome is the player stopped and detained, or evading until heat decays. No lethal rung and no power fantasy. If weapons enter the game later, an armed escalation is a flagged exception with a sober fail state and leadership sign-off.
4. **Civilians are people.** They recede, witness or freeze; not shields, not ammo, not comedy.
5. **Proportionality and exits.** Response scales with what happened and how visible it was. Exits always exist: break line of sight and wait, leave the district, a safe-out if design adds one, or surrender.
6. **No corruption comedy** in v1. Informal negotiation is a sensitive topic and not a default mechanic.
7. **Traffic duty is the everyday face.** Junction officers dominate the look; the ladder tightens only because of the player.

## 4. Everyday presence [P]

- **Junction duty**: an officer at a duty POI. **[Architect ruling 5]** duty/station kinds belong in the requested `poi` `kind` registry (e.g. `police_duty`, `police_station`); until that layer exists, `props` or `landuse` are stopgaps.
- **Foot patrol and slow patrol vehicles**: low density, zone-weighted. A patrol car is a **Traffic vehicle** (Traffic spawns and drives it, with occupants as part of the vehicle) [A: only Traffic spawns ambient vehicles; NPC must not drive vehicles].
- Officers use the same tier caps; a far officer is Statistical/Lite (not a unique person), a near one is Animated/Full, and anyone interacting with the player is Full.

## 5. Wanted state

```
WantedState { level 0..5, heat, last_known_pos_enu, last_known_time, confidence, flags }
```
[P] Not an Architect contract. Heat rises from `Dow.Npc.WitnessReport`, officer perception and confirmed gameplay events (for example a vehicle hit reported by Vehicle); it decays when unseen. The player is not auto-identified citywide at level 1.

**Ownership/exposure [P]:** NPC computes it (it needs perception and officer state) and publishes `Dow.Npc.WantedChanged` [Architect ruling 3: `Dow.Npc.<Event>`, NPC publishes, Mission/Audio/Gameplay subscribe]. Gameplay owns UI. **Save:** a `wanted` field inside the NPC save section, or a separate section, via **`IDowSaveParticipant`** [Architect ruling 4; `ISaveParticipant` is wrong]. Post-M2 unless pulled forward.

## 6. Response ladder [P]

| Level | Name | City | Officers |
|---|---|---|---|
| 0 | Clear | everyday presence | duty/patrol |
| 1 | Attention | nearby civilians may watch | closest officer approaches to **question or warn**; no citywide call |
| 2 | Local pursuit | crowd recedes from the chase path | local officers follow and detain; small same-district backup |
| 3 | Area search | some stands/junctions tighten; density thins on search streets | search last-known, watch exits, soft checkpoints on a few major roads |
| 4 | Coordinated intercept | wider recede | several units share last-known, improvised road blocks on obvious arterials (aim: stop and detain) |
| 5 | City pressure | travel is expensive; ordinary life continues elsewhere | persistent search, more blocks; intended exits are hide, wait, safe-out, or surrender |

Backup is delayed and imperfect; officers spawn at stations/incoming roads/off-camera tiles, never on top of the camera.

## 7. Interaction with Traffic (requests, not control) [P, contract-request]

NPC/Police may **request**; Traffic **executes**, since only Traffic spawns and drives ambient vehicles [A]:

| Request (proposed) | Notes |
|---|---|
| `Dow.Npc.BackupRequest` (class: patrol, district) | Traffic spawns a patrol vehicle using its own spawn path (`IVehicleFactory`, `class_id`) |
| `Dow.Npc.RoadblockRequest` (link, tightness: filter/closed) | Traffic applies it to its lane graph; `ITrafficQuery::set_density` is an existing coarse tool |
| `Dow.Npc.PursuitRequest` / `Cancel` (target `DowId`) | vehicle pursuit logic is Traffic's |

Foot pursuit is NPC-only and uses the same navigation as civilians with higher haste and more carriageway use.

## 8. Officer behaviour [P]

Activities: `DirectTraffic`, `Patrol`, `Watch`, `ApproachAndQuestion`, `PursueOnFoot`, `SearchArea`, `HoldCheckpoint`, `EscortToDetention`, `StandDown`. Questioning is a short scripted beat at Full tier. Detention transfers to a fail/hold flow owned by Gameplay (booking, release, what is lost) [Q]; there must be a bottom to the ladder. Stand-down peels units off as heat decays.

## 9. Not designed in v1

Player-as-police, special-forces raids, interrogation gameplay, humorous bribery, wanted stars as dominance achievement, snitch caricatures.

## 10. Answered vs open

Answered: police is an NPC archetype under `game/modules/npc` for M2, own module only if scope grows [Architect ruling 7]; `IWorldClock` / `IPlayerState` [ruling 7]; Vehicle/Traffic owns vehicle + driver entity [ruling 8]; event tags `Dow.Npc.<Event>` [ruling 3]; save interface is `IDowSaveParticipant` [ruling 4]; duty/station kinds go in the requested `poi` registry [ruling 5].
Open: wanted-state save shape (field vs section) [P]; detention/release flow owner [Q]; weapons in scope [Q]; real-uniform depiction [Q]; multi-district vs city-wide meter [Q]; whether Gameplay/GTA-1 wants any of the ladder in M2 (default: no) [Q].
