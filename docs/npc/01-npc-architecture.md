# NPC architecture

**Status:** Draft v0.1 — engine-agnostic  
**Audience:** GTA-1, Chief Architect, World Generation, Vehicle/Traffic, NPC/Police implementers

## 1. Goals

The NPC system makes Dhaka feel inhabited: streets, footpaths, markets, tea stalls, and transit edges stay busy in a way that matches time of day, weather, and place. It must do this at large counts, stay readable next to the player, and leave headroom for vehicles, world streaming, and gameplay.

Non-goals for this draft: final animation graphs, character art, networking, or engine module files.

## 2. Design principles

1. **Simulate many, detail few.** Most people are cheap entities in a crowd core. A small hero set carries full bodies, perception, and interaction.
2. **One behavioural contract, many representations.** A commuter on a far sidewalk and a commuter beside the player share the same role, schedule, and navigation rules. Only the execution fidelity changes.
3. **Data over branches.** Roles, densities, schedules, and gap-acceptance tables are assets World Gen and design can retune.
4. **City space is shared.** Pedestrians, vendors, rickshaws, and motor traffic co-own the carriageway. The architecture assumes Vehicle/Traffic is a peer, not a black box the peds dodge after the fact.
5. **Engine-agnostic core.** The design is a set of components, systems, and interfaces. Engine mappings are options, not requirements.

## 3. Dual representation

| Representation | Lifetime | Brain | Body | Typical use |
|----------------|----------|-------|------|-------------|
| **Hero agent** | Object / actor-like handle over an entity | Full utility + task graph, full perception and memory | Skeletal (or equivalent) animation, cloth, audio, hit reactions | Beside the player, conversations, police encounters, scripted beats |
| **Crowd entity** | Pure entity in the crowd world | Shared or stripped brain (see LOD) | Instanced mesh / impostor / density sample | Everyone else |

Promotion and demotion are continuous, not a one-way spawn. A crowd entity that enters the hero radius is *bound* to a hero handle; its components (pose, role, destination, memory seeds) transfer. When it leaves, the handle is released and the entity returns to the crowd world. Hysteresis avoids popping (see [crowd LOD](04-crowd-simulation-lod.md)).

Identity must survive promotion: the same vendor does not become a different person when the player walks up.

## 4. Layered system

```
┌─────────────────────────────────────────────────────────────┐
│  Population / density director                               │
│  zone weights × time-of-day × weather × wanted pressure      │
└────────────────────────────┬────────────────────────────────┘
                             ▼
┌─────────────────────────────────────────────────────────────┐
│  Schedule and activity selection  (utility)                  │
│  role + clock + needs + local attractions + interruptions    │
└────────────────────────────┬────────────────────────────────┘
                             ▼
┌─────────────────────────────────────────────────────────────┐
│  Task execution  (short behaviour trees / task graphs)       │
│  GoTo, Wait, Browse, Hail, Cross, Flee, IdleAdda, Vend…      │
└──────────────┬──────────────────────────────┬───────────────┘
               ▼                              ▼
┌──────────────────────────┐    ┌─────────────────────────────┐
│  Navigation and loco     │    │  Perception and memory      │
│  path + avoidance + gait │    │  sight / hearing / recall   │
└──────────────┬───────────┘    └──────────────┬──────────────┘
               ▼                              ▼
┌─────────────────────────────────────────────────────────────┐
│  Interaction                                                │
│  ped–ped, ped–vehicle, ped–player, ped–police               │
└────────────────────────────┬────────────────────────────────┘
                             ▼
┌─────────────────────────────────────────────────────────────┐
│  Presentation                                               │
│  animation, audio, vfx, UI hooks — fidelity follows LOD     │
└─────────────────────────────────────────────────────────────┘
```

Police AI sits on the same layers with a different role set and a wanted-pressure input from gameplay. It is a sibling module, not a fork of the whole stack. See [police AI](07-police-ai-wanted.md).

## 5. Suggested modules (logical, not file layout)

File and module names wait on Chief Architect conventions. Logically:

| Module | Responsibility |
|--------|----------------|
| **NPC.Core** | Entity layouts, role data, spawn/despawn, promotion, shared types |
| **NPC.Population** | Density director, budgets, streaming with the world |
| **NPC.Behaviour** | Utility, schedules, task graphs, ambient activity catalog |
| **NPC.Navigation** | Sidewalk / mesh / carriageway queries, crossing, local avoidance |
| **NPC.Crowd** | LOD tiers, flow fields, instancing hooks |
| **NPC.Perception** | Stimuli, sensors, memory, attention, witness packets |
| **NPC.Interact** | Ped–vehicle and ped–player contracts |
| **Police** | Wanted state, response ladder, officer roles, detention flow |

Public interfaces from these modules are the only things other teams should compile against.

## 6. Core components (generic ECS)

Names are conceptual. An engine may call these fragments, components, or fields.

**On every living pedestrian entity**

- `Transform` — position, heading, stance
- `RoleId` — behavioural archetype
- `LodTier` — current and pending tier
- `MoveRequest` / `MoveState` — desired velocity, gait, facing
- `NavGoal` — destination, path handle, crossing intent
- `Activity` — current utility winner and task-graph state
- `BudgetFlags` — what this entity is allowed to think this tick

**On Simulated and Hero tiers**

- `Schedule` — day's anchors (work, eat, pray-adjacent flow, homeward)
- `Needs` — fatigue, haste, social, shelter (rain)
- `Avoidance` — neighbours, radius, priority
- `StimulusInbox` — recent heard/seen events
- `Memory` — short ring buffer of places, people, threats

**On Hero only**

- `HeroBinding` — presentation handle, animation graph, dialogue hook
- `Attention` — current focus target, suspicion
- `Interactable` — player-facing options

**Population-side (not per-entity)**

- `ZoneDensity` — live counts vs targets
- `FlowField` — coarse heading for L3
- `WantedPressure` — city / district modifiers
- `EventBus` — horns, crashes, azan, weather, player crimes as typed events

Systems (processors) run in declared phases: *director → perception → utility → tasks → nav/avoidance → pose → presentation*. Phases are the contract; the engine scheduler is the Architect's choice.

## 7. Tick, budgets, and determinism

A fixed **think budget** caps how many entities run utility and path requests each frame. Rotation (a cursor over chunks) spreads work across frames. Avoidance and integration can run more widely than "brain" ticks.

Suggested default (to be replaced by a measured budget):

- Hero: every frame
- Simulated: brain at 4–10 Hz, loco at frame rate
- Proxy: loco / follow at frame rate or 15–20 Hz, no personal utility
- Flow: field update 1–2 Hz, no per-person tick

The director must stay **streaming-safe**: as world tiles load and unload, entities on outgoing tiles despawn or migrate, and incoming tiles fill toward their density target. No requirement for full-city persistence of every walk in v1; hero-relevant people (a named vendor the player just spoke to, an officer in pursuit) should persist or rehydrate.

Full determinism is desirable for debug replays but is not a v1 requirement unless the Architect mandates it for net-play or QA. Interfaces should avoid hidden random calls; seed from a per-entity random component.

## 8. Events and the player

The NPC runtime consumes, and sometimes emits, typed events:

**Inbound (from world, traffic, gameplay, audio):** time-of-day, weather, zone change, vehicle horn, vehicle approach, collision, shot, shout, public announcement, wanted-level change, POI open/close.

**Outbound:** pedestrian blockage of a lane, crossing-intent field, witness report, hail-rickshaw request, crowd panic pulse, detention request.

The event schema is an open interface to the Chief Architect. Until then, treat events as `{type, position, radius, intensity, instigator, lifetime}`.

## 9. Engine mapping options

These are illustrations, not a recommendation.

| Concept here | Unreal option | Unity option | Custom / other |
|--------------|---------------|--------------|----------------|
| Crowd entity | Mass entity + fragments, Mass processors | DOTS entity + IComponentData + ISystem | Custom SoA ECS or job queue |
| Hero agent | AActor / Character bound to a Mass entity | GameObject / MonoBehaviour bound to an entity | Scene node bound to an entity id |
| Avoidance | Mass avoidance / ZoneGraph, or Detour Crowd | Unity Crowd / custom ORCA job | ORCA / RVO2 job, or flow + local repulsion |
| Nav queries | NavMesh + custom graph | NavMesh + custom graph | Recast/Detour or in-house mesh + graph |
| Task graphs | StateTree / Behaviour Tree, or Mass StateTree | Behaviour Designer / custom, or ECS state | Data-driven task graph VM |
| Instancing | ISM / Hierarchical ISM / Niagara for L3 | Entities Graphics / GPU instancing | GPU instancer or impostor pass |

Until an engine is chosen, implementation talk stays at components, systems, and interfaces.

## 10. Open questions for this document

- Confirmed engine, plugin vs module layout, API export macros / visibility, and naming prefixes (Chief Architect).
- Is there a shared simulation clock and job system we must register into?
- Save model: which agents persist?
- Are NPCs involved in combat as a general system, or only in police / scripted cases?

