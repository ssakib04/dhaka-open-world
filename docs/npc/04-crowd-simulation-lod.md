# Crowd simulation and LOD tiers

**Status:** Draft v0.1 — engine-agnostic  
**Related:** [architecture](01-npc-architecture.md), [navigation](03-pedestrian-navigation.md)

## 1. Goal

The city should read as crowded where it is crowded (intersections, markets, bus stands, peaks) without spending a hero brain and a full skeleton on every person in the far street. LOD is the main scalability tool. It is also a **gameplay** tool: the ring around the player must stay believable because that is where the player judges the world.

A Mass-style / ECS approach is the default *shape* of the crowd core: homogeneous chunks of entities, systems that run over many at once, and a hard think budget. That shape does not require a particular engine product.

## 2. Five tiers

| Tier | Name | Count role | Brain | Motion | Body | Perception |
|------|------|------------|-------|--------|------|------------|
| **L0** | **Hero** | Tiny (tens) | Full utility + task graph | Full path + avoidance + anim root | Skeletal or equivalent, audio, reactions | Full sight / hearing / memory |
| **L1** | **Simulated** | Hundreds in the mid ring | Utility at low Hz, thin task graph | Path follow + local avoidance | Instanced skinned or simplified rig, reduced anim set | Cheap sensors, short memory |
| **L2** | **Proxy** | Many, mid-to-far | No personal utility; canned or inherited intent | Follow graph edge, stream, or simple steering; weak avoidance | Instanced mesh, cycle or baked locomotion | Event radius only (very loud / very close) |
| **L3** | **Flow** | Far background, large counts as aggregate | None per person | Density / flow field, possibly GPU particles or mesh cards | Impostors, cards, or a density visualisation | None; may still *contribute* to a murmur / density look |
| **L4** | **Culled** | Off-screen, far, or over budget | None | None | None | None; the director only keeps a *count debt* so the tile can refill |

Numbers in the "count role" column are intentions, not budgets. Real caps come from the Chief Architect's frame and memory budget. A starting *proposal* to argue over, not a commitment: L0 ≤ 32, L1 ≤ 400, L2 ≤ 2,000, L3 as needed per view, city-wide "alive" pressure of several thousand including culled debt. Replace these after a vertical slice.

## 3. Promotion and demotion

A **director system** assigns tiers from:

- Distance to the player (or camera)
- Importance: in a pursuit, just interacted, blocking a lane the player is in, named, or on a market the player is facing
- Visibility (off-screen demotes faster)
- Remaining budget

**Hysteresis:** each boundary has an inner and outer radius (or a time window) so agents do not flicker. Promotion L2→L1→L0 copies pose, role, destination, and a memory seed; demotion copies back and releases the hero handle.

**Seamless identity.** A tea-stall loiterer the player glanced at must not pop clothes, gender, or role when they become L0. Presentation seeds (mesh, palette, body scale) live on the entity at L1+ and should be stable.

**Far-to-near fabrication.** An L3 flow that the player approaches must *nucleate* individual L2/L1 entities with role mixes that match the zone's table, not a single cloned mesh.

## 4. What each tier is allowed to skip

To keep the contract sharp:

- **L0** may run everything in this design set, including player interaction and police detention.
- **L1** runs crossing with gap acceptance, marketplace browse, adda occupancy, and cheap perception. Dialogue and fine gestures are optional.
- **L2** may cross only at annotated seams or with the stream; no mid-path gap math every frame. No personal adda slots (the stall still looks occupied via a few L1 and a count).
- **L3** never pathfinds. It is a heading and a density. It must not cause collisions the player can hit; if the player is about to enter, nucleate L2 first (a short "wake" radius).
- **L4** is a number on a tile. When the tile wakes, spawn toward the target mix.

Collision: the player and vehicles should meet solid bodies for L0–L2 in the near field. L3 must yield real agents before contact.

## 5. Density director

Each World Gen **zone** (or tile) has:

- A target density curve by time of day and day type (weekday, Friday, holiday)
- A role mix (commuters dominate a business district at 09:00; vendors and shoppers dominate a kitchen market; loiterers peak at evening tea)
- Caps and a spill rule (overflow onto adjacent streets rather than piling into a mesh)

The director tries to match live counts to targets with spawn and despawn at **cull-safe edges** (behind camera, down an alley, out of a doorway), never in the player's fovea.

Wanted pressure and panic events can **suppress** or **redistribute** density (people recede from a crash or a chase) without emptying the city.

Weather modulates both density and gait (see behavioural system).

## 6. Avoidance and fields

- **L0–L1:** neighbour avoidance (ORCA/RVO or engine equivalent) plus obstacle queries.
- **L2:** cheaper separation or lane following on the graph; skip pairwise with everyone, maybe only with nearby L0–L1 and vehicles.
- **L3:** a **flow field** updated at 1–2 Hz from the footway graph and major destinations (stations, offices, markets). This is also a hint for L2 spawn headings.

Markets and junction scrums should stay richer (more L1) than an empty residential street at the same distance.

## 7. Presentation hooks

The NPC system does not own the renderer. It publishes, per entity or per instance batch: transform, gait, LOD, presentation seed, and a small state tag (`walk`, `wait`, `sit`, `cross`, `vend`). An art/engine presentation layer binds those to meshes, animation, and audio.

Audio: Hero/Simulated may play footsteps and barks under a voice budget. Far crowds are a **bed** plus occasional close samples, not N voice lines.

## 8. Debug

We will need, when implementation starts: heat maps of density vs target, per-tier counts, think-budget overflow, promotion flicker counters, and a "force this agent to L0" picker. Not in this draft's scope to build.

## 9. Open questions

- Official caps after the Architect's budget and the art team's mesh cost.
- GPU instancing / impostor ownership (rendering team vs NPC).
- Whether L3 is ever a literal GPU particle crowd or always nucleated meshes.
- Split-screen or cinematic cameras: extra hero rings?

