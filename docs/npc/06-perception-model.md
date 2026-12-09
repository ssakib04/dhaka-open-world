# Perception model

**Status:** Draft v0.1 — engine-agnostic  
**Related:** [architecture](01-npc-architecture.md), [behaviour](02-behavioural-system.md), [police](07-police-ai-wanted.md)

## 1. Role of perception

Perception is how the living city *notices*: a horn, a crash, a shout, the player running, an officer approaching, a stall being set up. It feeds utility interrupts, crowd recede, witness reports, and police awareness. It is not a stealth-sim of military sensors. It should feel human: partial, noisy, short-memoried, and worse in a loud street than in a quiet para.

Only L0 (Hero) and L1 (Simulated) run personal perception. L2 may react to a very loud event in a radius. L3–L4 do not perceive.

## 2. Stimuli

A stimulus is a typed event or a queried world fact, not a unique object type per sense.

```
Stimulus {
  type        // Horn, Brake, Crash, Shout, Shot, Footfall, PlayerVisible,
              // OfficerVisible, VehicleApproach, Alarm, PublicCall, …
  position
  instigator  // entity id if any
  intensity   // 0..1 after source strength
  radius      // max travel, before masking
  lifetime
  tags        // e.g. player-related, violent, traffic, social
}
```

Sources: Vehicle/Traffic (horn, approach, crash), gameplay (shots, alarms, wanted flashes), NPC themselves (shout, hail), a player movement/stance publisher, World/audio (azan as a *place-pulse*, not a command to animate prayer unless later designed carefully).

## 3. Sight

**Model.** A forward cone (FOV), a max range, and an occlusion query against world geometry (and large vehicles). Acuity falls with distance and with angle from the facing direction. Moving, unusual, or threat-tagged targets are easier to pick than still background people.

**Recognition is not binary.** At long range an agent may register "a person running" without "the player." Identity confidence ramps with distance, duration of view, and distinctiveness (a unique vehicle, a recent interaction). Police use the same model with different curves (see wanted doc), not a magic "always know the player" flag at street scale.

**LOD.** L0: cone + occlusion at a decent rate. L1: cheaper cone, coarser occlusion (maybe only against a simplified world or last-known cover), lower rate. Both are budgeted; not every L1 traces every frame.

**Illumination and weather** (if the world publishes them) shorten range at night and in heavy rain. Optional in v1 if those signals exist.

## 4. Hearing

**Model.** Spheres (or capsules along a street canyon if we later get a cheap acoustic hint) with intensity falling by distance. Urban **masking**: a busy arterial raises the noise floor, so a far horn or footfall is dropped. A quiet residential street at night does the opposite.

Different types travel differently (a shot or crash much farther than a shout; a horn mid-range). Hearing does not require line of sight, but a very large building between source and listener can cut intensity if we have a cheap blockage test. If we do not, distance + noise floor is enough for v1.

**Habituation.** Repeated identical horns in a short window lose interrupt power. A sudden crash after quiet does not.

## 5. Memory

Each L0/L1 agent has a small **ring buffer**, not a knowledge graph.

| Band | Horizon | Contents |
|------|---------|----------|
| **Immediate** | ~1–5 s | Stimuli still in the inbox; drives this instant's interrupt |
| **Short-term** | tens of seconds to a few minutes | Last threat direction, last interesting object, "I am crossing," a vendor just served |
| **Episodic seeds** | until promotion loss or a longer timeout | A player who bumped them, an officer who questioned them, the stall they use every day (from schedule, not learned AI) |

Memories decay. They store: type, position or heading, instigator if known, confidence, and a timestamp. When an agent demotes from L0 to L1, keep a compact seed; from L1 to L2, drop personal memory except "this entity was important" flags the director may use to promote them again.

There is no long-term citywide memory of every civilian in v1. The **wanted system** holds the persistent gameplay memory (last known player area, witness reports). Civilians just contribute packets.

## 6. Attention and suspicion

L0 agents (and L1 at a coarser grain) have an **attention** slot: what they are facing and, if relevant, a suspicion score toward the player or a disturbance.

Suspicion rises with odd motion (sprinting in a quiet zone, repeated near-misses, a visible weapon if that gameplay exists) and falls with time and with "normal" context (lots of people run for a bus). Crossing a threshold can cause Watch, Recede, or a **witness packet**. It should not cause civilians to become fighters.

Police officers use a stricter attention curve and can enter a "watching / approaching to question" activity without civilians doing the same.

## 7. Witness reports

When a civilian (L0/L1) has enough confidence that a **gameplay-relevant** event involved the player (a hit-and-run, a visible assault, a shot), they may emit a witness packet to the police/wanted module:

```
WitnessPacket { time, position, event_type, player_confidence, heading_if_any, reporter_id }
```

Packets can be delayed, incomplete, or wrong about heading. Not every witness reports; haste, fear, and role weights apply. This is the main way ordinary people connect to the wanted ladder. There is no omniscient CCTV in v1 unless design later adds a specific system.

## 8. Performance

Perception is easy to overspend. Rules:

- Stimuli are spatial (a grid or hash) so agents query neighbours, not the world list.
- Sensor systems run at tier rates inside the think budget.
- Occlusion tests are pooled and culled by range.
- A global event (shot, big crash) is one broadcast with distance falloff, not N traces.

## 9. Open questions

- Does gameplay include weapons, stealth, or disguise? Curves change if yes.
- Is there a shared line-of-sight / audio service already planned by the Architect, or do we own cheap queries?
- CCTV, traffic cameras, or phone-footage flavour for later wanted rungs?
- How much false-negative is fun vs frustrating when the player is trying to escape?

