# Police AI and wanted-level response ladder

**Status:** Draft v0.1 — engine-agnostic  
**Related:** [perception](06-perception-model.md), [behaviour](02-behavioural-system.md), [architecture](01-npc-architecture.md)

## 1. What this is

The police and wanted systems are a **gameplay pressure loop**: they let the city react when the player causes public harm or is caught committing it, and they give the player a way to fail, hide, wait, or surrender. They are not a simulation of any real force, not a tactical shooter about "winning a war with the police," and not a stage for spectacle violence.

Officers are another behavioural role on the same NPC stack (navigation, perception, LOD, schedules), with different utility, different equipment presentation, and a link to a global **wanted state**.

## 2. Depiction principles (non-glorifying)

These are design constraints, not flavour text.

1. **Gameplay, not endorsement.** The system models heat, search, and detention as rules. It does not present officers as action heroes, or as a faceless target gallery.
2. **No real unit branding or real tactics manuals.** Do not name or costume after specific real organisations, special units, or notorious methods. A fictional municipal traffic and patrol service is enough. If the project later wants recognisable Dhaka texture (uniform colour, intersection duty), that is an art/design review, not an invitation to copy real operations.
3. **Detention first.** The default successful outcome for the system is *the player is stopped and detained*, or *the player evades until heat decays*. Lethal force is not a default rung on the ladder and is not a reward state. If a later milestone must handle an armed player, treat it as danger and a hard fail path, not as a power fantasy.
4. **Civilians are people.** Crowds recede, witness, or freeze. They are not shields, not ammo, and not comic collateral.
5. **Proportionality and exits.** Response scales with what the player did and how visible it was. There are always exits: break line of sight and wait, leave the district, use a hide/safe location if design adds one, or surrender / submit to detention.
6. **No corruption comedy in v1.** Informal negotiation is a sensitive real-world topic. It is **not** a default mechanic and must not be a joke. If leadership later asks for it, it needs its own ethical review.
7. **Traffic duty is the everyday face.** The most common officer in the world is someone directing or standing at a junction, not someone in a chase. Everyday presence should dominate the look of the city; the ladder only tightens when the player causes it.

## 3. Everyday police presence

Before any wanted heat:

- **Junction duty:** an officer (or a pair) at authored or generated duty POIs, facing traffic, with a short adda-like idle when idle. This is ambient, like tea stalls — it sells the city.
- **Patrol walkers or slow patrol vehicles:** low density, zone-weighted (more on arterials and civic sites). They notice via the ordinary perception model.
- **Stations and outposts:** World Gen POIs used as spawn, report, and detention endpoints — not raid dungeons.

These agents use the same LOD rules. A far junction officer can be L2; a player-facing one should promote.

## 4. Wanted state

A small global (or per-district) state, published to NPC, Traffic, and UI:

```
WantedState {
  level            // 0..5, see ladder
  heat             // continuous, feeds decay and promotion to the next level
  last_known_pos   // may be stale
  last_known_time
  confidence       // from witnesses / officers, not omniscience
  flags            // vehicle involved, district only, etc.
}
```

Heat rises from **witness packets**, **officer perception**, and **direct gameplay events** (a hit confirmed by the simulation, etc.). Heat decays when the player is unseen and time passes; decay is slower at higher rungs and while officers still have a fresh last-known position.

The player is not auto-identified citywide at level 1. Confidence and last-known age matter. A disguise or vehicle change, if those exist later, should actually help.

UI (stars, a meter, a radio sting) is a presentation choice for a gameplay/UI owner. This module publishes the state.

## 5. Response ladder

| Level | Name | What the city does | What officers do | Player read |
|-------|------|--------------------|------------------|-------------|
| **0** | **Clear** | Everyday presence only | Duty and patrol | No heat |
| **1** | **Attention** | Nearby civilians may watch | Closest officer(s) look, may approach to **question or warn**; no citywide call | "I am being noticed" |
| **2** | **Local pursuit** | Immediate crowd recedes from the chase path | Local officers try to **follow and detain**; a small backup request in the same district; last-known is radioed locally | "I should leave this street" |
| **3** | **Area search** | Some stands and junctions feel tighter; density may thin on the search streets | Search the last-known area, watch exits, **soft checkpoints** on a few major roads (slow, question, not an armoured siege) | "This district is looking for me" |
| **4** | **Coordinated intercept** | Wider recede; some routes feel unwise | Several units share last-known, attempt to cut off with **road blocks** on obvious arterials, still aiming to stop and detain; Traffic is asked to hold or filter those links | "Leaving will be hard" |
| **5** | **City pressure** | Travel is expensive; ordinary life still exists a few streets over — do not empty the metropolis | Persistent search, more blocks, station-to-station coordination; **intended exits** are hide and wait, reach a designated safe-out if one exists, or surrender | "I need to disappear or give up," not "I must gun my way out" |

Backup is delayed and imperfect. Officers can lose the player. They should not spawn on top of the camera. They should not be endlessly cloned in front of the player; use stations, incoming roads, and off-camera tiles.

**Armed escalation** is deliberately off this default ladder. If a later design adds it, it should be a flagged exception (player used a weapon, the event was confirmed) with a sober fail state — and it still needs a leadership sign-off.

## 6. Officer behaviour

Officers reuse utility + task graphs with a police activity set:

- `DirectTraffic`, `Patrol`, `Watch`, `ApproachAndQuestion`, `PursueOnFoot`, `RideAlong` (vehicle driven by Traffic), `SearchArea`, `HoldCheckpoint`, `EscortToDetention`, `StandDown`.

**Questioning (level 1–2).** A short scripted beat at L0: hail, approach, ask to stop. The player can comply (detention or a warning and decay, depending on heat) or leave (which may raise heat). Do not require a minigame of dialogue in v1 unless a dialogue owner exists; a small prompt is enough.

**Pursue.** Foot chase uses the same nav as civilians but with higher haste, more carriageway use, and cooperation (one follows, one cuts if a second unit exists). Vehicle pursuit is requested from Traffic (`PursuitRequest`); this module does not simulate cars.

**Search.** Officers move between last-known, nearby exits, and checkpoints. They investigate stimuli (a crash, a shout) with ordinary perception.

**Detention.** On contact plus a "player is in a detainable state" (stopped, cornered, complied, or a clearly failed escape), transfer to a **fail/hold flow**: fade or a short scene, release later with heat reset or reduced. The exact flow (booking, hospital if injured, fine) is a gameplay decision still open — but it must exist so the ladder has a bottom.

**Stand down.** When heat decays, units peel off and return to duty. The city should visibly relax.

## 7. Vehicles and road blocks

NPC/Police *request*; Traffic *executes*:

- `BackupVehicleRequest` (class: patrol, not "special forces")
- `RoadblockRequest` (link id, tightness: slow-and-check vs closed)
- `PursuitRequest` / `PursuitCancel`

Blocks should look improvised and civic (a car sideways, officers standing), not militarised, at least through level 4.

## 8. What we will not design in v1

- Player-as-police.
- Special-forces raids, torture, or "interrogation gameplay."
- Humorous bribery.
- Collecting wanted stars as an achievement of dominance.
- Civilian snitches as a cartoon type; witnessing is situational and already specified.

## 9. Open questions

- Exact number of rungs and the UI metaphor (GTA-1 / design).
- Detention and release: where, how long, what is lost (money, time of day, vehicle).
- Does the project include weapons at all?
- Multi-district wanted vs a single city meter.
- How Traffic wants to implement checkpoints without deadlocking the city's economy of cars.

