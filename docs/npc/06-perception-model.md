# 06 — Perception model (Godot-aligned)

**Status:** Draft v0.3 (Architect rulings folded in). Tags: **[A]** Architect docs, **[Architect ruling]**, **[P]** still-unconfirmed proposal, **[Q]** still open.

## 1. Role

Perception is how the living city notices: a horn, a crash, a shout, the player running, an officer approaching. It feeds interrupts, crowd recede, witness reports and police awareness. It is human-like (partial, noisy, short-memoried), not military sensors. It must fit the 0.05 ms perception slice plus the Full/Animated slices (04 §5) [P].

## 2. Integration with the event bus

[A] Events are `{tag, source_id, pos_enu, payload(json)}`, tag style `Dow.<Module>.<Event>`; the bus lives in `libs/dow_core` (engine-free) and is bridged to Godot signals; **Gameplay owns it**; publishers must not depend on subscribers [A: INTEGRATION §3.6].

**[Architect ruling 3]** Tags NPC emits are `Dow.Npc.<Event>` (example: `Dow.Npc.SawVehicle`). **NPC publishes; Mission, Audio and Gameplay subscribe.** The unofficial names `npc_saw_gunshot` and `npc_saw_crash` are **renamed and retired**. A `contract-request` issue assigned to the Architect is drafted (not filed) in [contract-requests-DRAFT.md](contract-requests-DRAFT.md).

World-side stimuli remain other modules' tags (for example `Dow.Vehicle.Crash` [A]). NPC *consumes* those, runs perception, and *publishes* `Dow.Npc.Saw*` / `Dow.Npc.WitnessReport` when an agent actually noticed. Who publishes gunshot/shout/alarm *stimuli* (Gameplay, once weapons exist) is still [Q] and is not in M2 scope.

| Direction | Tag | Notes |
|---|---|---|
| NPC publishes | `Dow.Npc.SawVehicle` | Architect's example |
| NPC publishes | `Dow.Npc.SawCrash` | replaces `npc_saw_crash` |
| NPC publishes | `Dow.Npc.SawGunshot` | replaces `npc_saw_gunshot`; unused until weapons exist |
| NPC publishes | `Dow.Npc.WitnessReport`, `Dow.Npc.CrowdPulse` | see §6 and 05 |
| NPC reads | `Dow.Vehicle.Crash` [A], `Dow.Vehicle.Horn` [P] | stimuli |
| NPC reads | `IPlayerState`, `IWorldClock` | **not** bus tags; read-only interfaces in `libs/dow_core`, Gameplay-owned [Architect ruling 7] |
| NPC reads | weather | still [Q]; no M2 signal |

## 3. Tier rules [P]

| Tier | Perception |
|---|---|
| Statistical | none |
| Lite | none; may be woken (promoted) by a loud event in a radius |
| Animated | cheap: event inbox + range check; no ray queries; short memory |
| Full | sight cone + occlusion (capped ray queries through `IWorldQuery::raycast`), hearing with masking, memory ring, attention/suspicion |

## 4. Stimuli [P]

```
Stimulus { type, pos_enu, instigator (DowId or none), intensity 0..1, radius_m, lifetime_s, tags }
```
Stored in a spatial hash (about 8-16 m cells) so agents query neighbours, not the whole list. A global event (shot, crash) is **one broadcast** with distance falloff, not N traces.

## 5. Sight, hearing, memory

- **Sight (Full)**: forward cone, max range, acuity falling with distance and angle; moving/unusual targets more salient; recognition of the **player** ramps with distance and time rather than flipping on. Occlusion by `IWorldQuery::raycast` (thread-safe, never blocks [A]); ray count per frame capped (about <= 16 total) [P]. Night/time-of-day modifiers use `IWorldClock` [Architect ruling 7]. Weather modifiers only if a weather signal exists later [Q].
- **Hearing (Full/Animated)**: intensity falls with distance and a **noise floor** that rises on busy arterials (urban masking). **Habituation**: repeated identical horns lose interrupt power; a crash after quiet does not. No acoustic geometry; distance and noise floor only for M2.
- **Memory (Full)**: small ring buffers: immediate (about 1-5 s), short-term (tens of seconds to a few minutes), episodic seeds (until demotion/timeouts). Stores type, position/heading, instigator, confidence, timestamp. Demotion Full->Animated keeps a compact seed; Animated->Lite drops personal memory except an "important" flag. No city-wide long memory of civilians.

## 6. Witness reports [P]

When a Full (or capable Animated) agent has enough confidence that a gameplay-relevant event involved the player, it may emit `Dow.Npc.WitnessReport` `{time, pos_enu, event_type, player_confidence, heading_if_any, reporter DowId}` on the bus (Mission, Audio and Gameplay may subscribe [Architect ruling 3]). Reports can be delayed, incomplete or wrong. The wanted/police logic (07) consumes them. No omniscient CCTV in v1.

## 7. Determinism and cost

Per-agent perception RNG is seeded from the `DowId` and the sim tick [A: seeds explicit]. All sensor work is budgeted per tick and staggered; sensors must not allocate [A].

## 8. Answered vs open

Answered: bus ownership/format; `Dow.Npc.<Event>` publish/subscribe rule and the rename of `npc_saw_*` [Architect ruling 3]; `IWorldClock` / `IPlayerState` [ruling 7]; `IWorldQuery::raycast` exists and is non-blocking.
Open: `Dow.Vehicle.Horn` (and brake) as a Vehicle-owned tag [P/Q]; weather [Q]; weapons/stealth in scope [Q]; shared LOS/audio service vs ours [Q]. The event-tag `contract-request` is drafted, not filed.
