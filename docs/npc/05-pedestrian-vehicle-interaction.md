# Pedestrian–vehicle interaction

**Status:** Draft v0.1 — engine-agnostic  
**Related:** [navigation](03-pedestrian-navigation.md), [behaviour](02-behavioural-system.md), [dependencies](08-dependencies-interfaces.md)

## 1. Shared space

Dhaka mixed traffic is the interaction model: buses, trucks, private cars, CNG autos, cycle rickshaws, motorbikes, carts, and people share the same surface, often at low speed, with a lot of negotiation and a lot of horn. Pedestrians do not only "wait for a walk signal." Vehicles do not only "always have right of way." The two systems have to negotiate every frame in the near field.

NPC owns pedestrian decisions (when to step, when to wait, when to weave, when to recede). Vehicle/Traffic owns vehicle decisions (when to yield, when to creep, when to horn, when to stop). The **shared language** is a small set of fields and events, not each side reading the other's internals.

## 2. Shared language (contract sketch)

Traffic should expose, at least:

- Vehicle pose, velocity, bounding volume, vehicle class, and a "creep / stop / rolling" state, for agents in a query radius.
- Predicted arrival at a point or a short corridor (`TimeToArrival`, or a reserved interval).
- Horn and brake events.
- A way to **accept a hail** and to attach a passenger (rickshaw, CNG, bus stop boarding — boarding can be later).

NPC should expose, at least:

- Pedestrian occupancy and a **crossing-intent** or **walk-along-intent** corridor (cheap, short-lived).
- A yield / priority hint (this stream is committed).
- Hail requests at stands and along edges.
- Panic or recede pulses that should slow local traffic.

Both sides agree a **priority / class table**: a creeping rickshaw and a pedestrian stream can interleave; a moving bus is deferred to unless it is already stopped; a committed pack in a jam can flow between crawling vehicles.

## 3. Behaviours

### 3.1 Yielding

Yielding is inconsistent on purpose, but not random noise.

- At a marked crossing or when traffic is already stopped, pedestrians step with confidence and vehicles are asked to hold.
- At mid-block, pedestrians usually wait for a gap unless haste is high or traffic is crawling.
- Vehicles may **creep** into a crowd rather than treat it as a solid wall; pedestrians then **part and re-form**. This is a joint tune with Traffic. It must not look like people being mown or like cars ghosting through bodies.
- Role and haste change patience. A late commuter steps earlier; an adda-goer does not.

### 3.2 Weaving

When traffic is slow or jammed, agents may path *through* gaps between vehicles (the `Weave-through` crossing style). Rules:

- Only if vehicle speed is below a threshold.
- Body must fit the gap with a margin.
- Motion is sideways-forward, no sliding through chassis.
- If the gap closes, stop or back out; do not clip.
- Hero/Simulated only; Proxies wait or cross at a seam.

### 3.3 Horn as a social signal

A horn is a **perception event**, not just a vehicle VFX. Nearby agents:

- Glance (`Watch`) if the horn is close and they are in or near the lane.
- Hurry or sidestep if the horn is directed at their crossing.
- Ignore far or habitual honking (urban masking — see perception). Constant horn spam must not produce a wave of startle animations.

### 3.4 Near-misses and hits

- **Near-miss:** legal and useful. Trigger a short startle or shout at L0/L1, a memory of caution, maybe a small wanted or attention hook if the instigator is the player and witnesses exist.
- **Player (or AI) hit:** a serious event. The struck agent (if L0/L1, or promoted on impact) plays a hit/fall, nearby people recede or gather, and a witness packet may go to the wanted system. This is consequence, not comedy. Tuning should make careless driving costly in gameplay pressure, not a toy.
- Ghosting through L3 crowds is forbidden; wake a solid ring first.

### 3.5 Walk-along the kerb

People walking in the edge of a live lane (blocked sidewalk) should be visible to vehicle AI as slow kerb-side occupancy so Traffic can pull around them. Pedestrians should hug the kerb and face traffic when possible.

## 4. Rickshaws and other service vehicles

Rickshaw pullers are people *and* vehicles. Proposal, repeated for the Traffic team:

| Concern | Owner |
|---------|--------|
| Stand occupancy, hunt/idle/tea utility, accepting work, player talk, off-seat body | NPC |
| Chassis motion in mixed traffic, collision, passenger attach, fare path | Vehicle/Traffic |
| Hail from a pedestrian or the player | NPC emits `HailRequest`; Traffic assigns or rejects a vehicle; NPC puts the passenger into an `InVehicle` state and culls or attaches the body |

CNG and bus boarding can reuse the same hail/board contract later. Until the contract exists, pedestrians only *wait at stands* so the street still reads correctly.

## 5. Player vehicle

The player's vehicle is a high-importance traffic object:

- Aggressive speed toward a crowd should part L0/L1 early (recede), not at the bumper.
- Repeated near-misses or hits feed perception and the wanted ladder (witnesses, not a magic "you drove badly" flag alone).
- Horn from the player works like any horn, with a slightly higher attention weight.

## 6. Tuning principles

- Prefer **negotiation at low speed** over either side always winning.
- Avoid both extremes: pedestrians as bowling pins, and pedestrians as immovable walls.
- Dhaka flavour is in gap tightness, pack crossings, kerb walking, and horn literacy — not in cruelty or slapstick.
- All numeric thresholds (gap seconds, creep speed, horn ignore radius) are data.

## 7. Open questions

- Traffic team's actual query API and update rate.
- Whether vehicles will read a pedestrian occupancy grid, or only individual nearby agents.
- Bus and CNG boarding in v1 or later.
- Physics ownership on a pedestrian strike (NPC body vs vehicle impulse).

