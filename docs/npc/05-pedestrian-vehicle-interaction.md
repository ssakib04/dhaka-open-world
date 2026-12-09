# 05 — Pedestrian-vehicle interaction (Godot-aligned)

**Status:** Draft v0.3 (Architect rulings folded in). Tags: **[A]** Architect docs, **[Architect ruling]**, **[P]** still-unconfirmed proposal, **[Q]** still open.

## 1. Shared space and ownership

Dhaka mixed traffic is the model: buses, CNGs, cycle rickshaws, bikes, cars and people share low-speed space with a lot of negotiation. Ownership [A]:

- **Traffic** (`libs/dow_traffic_logic`, `game/modules/traffic`) runs lane-graph logic and decides vehicle behaviour; only Traffic spawns ambient vehicles [A: INTEGRATION §4].
- **Vehicle** (`libs/dow_vehicle_api`) exposes `IVehicle`, `IVehicleFactory`; Traffic drives vehicles only through `set_control` or Kinematic-LOD pose updates [A: §3.3].
- **NPC** decides pedestrian behaviour, **must not drive vehicles directly**, and enters vehicles only through `IVehicle::request_enter(agent, Seat)` / `exit(agent)` [A: §3.4, ARCH §5].

Everything below that needs Traffic to expose more is a `contract-request` [A process: INTEGRATION §1.4], not an assumed API.

## 2. What the Architect's contracts give NPC today

`ITrafficQuery` (Traffic -> others): `signal_state(node_id, group_id)`, `nearest_lane(pos_enu, mode)`, `lead_vehicle(lane_id, s_m)`, `request_spawn_zone(...)`, `set_density(region, scalar)` [A: §3.3]. `IVehicle::state()` returns `VehicleState {id, pos_enu, yaw_rad, speed_mps, health01, lod}` [A].

Usable for pedestrians today:
- `signal_state` for signal crossings (whether a pedestrian group exists is not stated [Q]).
- `nearest_lane(pos, mode)` to find which lane a crossing seam crosses and its direction.
- `lead_vehicle(lane_id, s_m)` returns the vehicle **ahead** of a position along a lane — not sufficient on its own for a mid-block gap.
- `set_density(region, scalar)` is an existing way for NPC to ask Traffic to thin traffic in an area (for example a market) [A name, P use].

**[Architect ruling 6]** Add `ITrafficQuery::vehicles_approaching(point, radius, horizon_s)`, returning id, position, velocity and time-to-point. It is **read-only and main-thread**. **Vehicle owns it.** The signature is to be agreed with Vehicle through a `contract-request` (drafted in [contract-requests-DRAFT.md](contract-requests-DRAFT.md), **not filed**). This role **accepts that signature** as written and will not invent a parallel query.

Proposed C++ shape, matching the ruling (for the Vehicle-owned header; not defined here as ours):

```cpp
// Owned by Vehicle / ITrafficQuery. Read-only, call from the main thread.
struct ApproachingVehicle {
  DowId id;
  Vec3d position;       // ENU metres
  Vec3d velocity;       // m/s, ENU
  float time_to_point_s;
};
// vehicles_approaching(point, radius, horizon_s) -> sequence of ApproachingVehicle
// (container / out-buffer shape is Vehicle's to set; NPC will consume a small fixed-capacity list).
```

## 3. Gap acceptance

Gap math uses `vehicles_approaching` once Vehicle lands it. Fallback until then [P]: no gap math; crossing at annotated seams uses a static danger-by-road-class/speed cost and a seeded wait; Animated pedestrians still look correct at low traffic density but vehicles will not be "read". Logged and counted.

Gap rule (data, per archetype) [P]: `accept if time_to_point_s > gap_threshold_s * haste * group_modifier / weather_caution`. Packs follow the leader. A committed crossing publishes a short-lived claim (see below).

## 4. Pedestrian intent to Traffic [P, contract-request]

The contract has no way for pedestrians to tell Traffic they are in the road. Proposed events on the bus (tag style `Dow.<Module>.<Event>` [A]):

| Tag (proposed) | Payload | Purpose |
|---|---|---|
| `Dow.Npc.CrossingClaimed` | edge or lane id, s range, expiry, count | Traffic slows/yields for a committed stream |
| `Dow.Npc.WalkAlongKerb` | edge id, side, expiry | kerb-side occupancy when footway is blocked |
| `Dow.Npc.CrowdPulse` | pos, radius, strength, kind (recede/panic) | local traffic should slow |

Traffic subscribes and uses it however its lane model allows. NPC publishes only from Animated/Full agents and from Statistical flows at crossings (as aggregate counts) to keep cost low.

## 5. Yielding and weaving [P]

- Formal crossing with stopped traffic: step with confidence; Traffic asked to hold via `signal_state` or the claim event.
- Mid-block: wait for a gap unless haste is high or traffic crawls.
- **Weave-through** only for Animated/Full, only when vehicle speed is below a creep threshold (shared table needed), body clearance margin required, no sliding through chassis, retreat if the gap closes.
- Vehicles may creep into a crowd; pedestrians part and re-form. This is tuned jointly with Traffic; no ghosting through Statistical/Lite (they are promoted before contact, see 04 §4).

## 6. Horn, near-miss and strikes [P]

- **Horn** is a perception stimulus, not just VFX. Proposed tag `Dow.Vehicle.Horn` (Traffic/Vehicle publishes) with habituation and urban masking on the NPC side (see 06).
- `Dow.Vehicle.Crash` is an example tag in the Architect's docs [A: §3.6] and is consumed as a stimulus. Hit/near-miss events from a vehicle striking an NPC are not defined [Q]; physical impulse ownership (vehicle body vs NPC body) is [Q] for Vehicle/Traffic.
- Consequence tuning: careless driving is costly (witness reports feed wanted pressure, see 07). No comedy.

## 7. Rickshaws, boarding, and the driver-behaviour interface

**[Architect ruling 8]** Vehicle and Traffic owns the vehicle and its **driver entity**. NPC supplies the human behaviour layer through a **driver-behaviour interface**. This covers rickshaw pullers. NPC still does not call `set_control` or vehicle physics [A].

**[Architect ruling 2]** `Seat` is defined by the Architect in `libs/dow_core` as `Driver`, `FrontPassenger`, `Rear[n]`. Do not redefine it. A puller binds with `Seat::Driver`. Boarding uses `IVehicle::request_enter(agent, Seat)` / `exit(agent)` [A].

The interface itself is still **[P]** (ownership is ruled; the C++ surface is not). Sketch for agreement with Vehicle/Traffic, to live in a reviewed public header (NPC or a thin shared header the Architect points at — not a second `Seat`):

```cpp
namespace dow {
enum class DriverBehaviourKind : uint16_t {
  WaitAtStand, HuntFare, Rest, Tea, InService, Flee, Interact
};
struct DriverBehaviourState {
  DriverBehaviourKind kind;
  Vec3d target_enu;
  float urgency01;
};
class IDriverBehaviour {                 // [P]
public:
  virtual ~IDriverBehaviour() = default;
  virtual DowId agent_id() const = 0;
  virtual void bind_vehicle(DowId vehicle, Seat seat) = 0;  // Seat from dow_core
  virtual void unbind_vehicle() = 0;
  virtual DriverBehaviourState state() const = 0;
};
} // namespace dow
```

Traffic still moves the chassis and the driver entity. NPC updates `IDriverBehaviour` (idle at a `rickshaw_stand`, tea, rest, flee, interact). Hail demand remains `Dow.Npc.HailRequest` [P]; assignment remains Traffic's [P].

The Architect's M2 has one drivable vehicle type plus >= 30 simulated vehicles [A: ARCH §6]. Boarding by ambient NPCs is still proposed as **post-M2**; M2 pedestrians wait at stands, and a bound puller can idle/tea/rest.

## 8. Player vehicle [P]

Aggressive approach toward a crowd should part Animated/Full early. Repeated hits/near-misses become witness packets, not a bare "bad driving" flag. Player state is read from `IPlayerState` [Architect ruling 7].

## 9. Answered vs open

Answered: who spawns/drives; how NPCs enter vehicles; `Seat` in `dow_core` [Architect ruling 2]; `vehicles_approaching` signature, ownership, thread rule [ruling 6]; driver-entity vs behaviour-layer split [ruling 8]; `IPlayerState` [ruling 7].
Open: horn/brake and strike-event tags and impulse ownership [Q]; CrossingClaimed / WalkAlongKerb / CrowdPulse still [P] until the event `contract-request` is accepted; creep threshold and priority table [P]; pedestrian signal groups [Q]; `IDriverBehaviour` C++ surface [P]; hail/assignment [P].
