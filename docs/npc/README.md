# Dhaka Open World — NPC and Human Behaviour

**Status:** Draft v0.1 (2026-12-04, Asia/Dhaka)  
**Owner:** NPC and Human Behaviour  
**Reports to:** GTA-1  
**Depends on:** Chief Architect, World Generation, Vehicle/Traffic  
**Intended repo path:** `/docs/npc/`  
**Working branch (later):** `feature/npc-ai`

This folder is a **box-local draft**. It is not in the git checkout and has not been committed or pushed. After GTA-1's "repo ready" note, these files are intended to land under `/docs/npc/` via a cloud agent on `feature/npc-ai`.

The design is **engine-agnostic**. Crowd and agent systems are described in generic data-oriented / ECS terms (entities, components, systems, budgets, lod tiers). Engine-specific mappings (for example Unreal Mass, Unity DOTS, or a custom ECS) appear only as options, pending the Chief Architect's engine choice.

## How to read

Read in order the first time. Later, jump by topic.

| # | Document | Contents |
|---|----------|----------|
| 1 | [NPC architecture](01-npc-architecture.md) | Layers, dual representation (hero vs crowd entities), modules, tick budgets, events |
| 2 | [Behavioural system](02-behavioural-system.md) | Archetypes, utility + task graphs, daily schedules, ambient activities |
| 3 | [Pedestrian navigation](03-pedestrian-navigation.md) | Sidewalk graph, informal crossing, jaywalking, dense markets |
| 4 | [Crowd simulation and LOD](04-crowd-simulation-lod.md) | Density director, five LOD tiers, promotion/demotion |
| 5 | [Pedestrian–vehicle interaction](05-pedestrian-vehicle-interaction.md) | Shared carriageway, gap acceptance, weaving, horns, rickshaws |
| 6 | [Perception model](06-perception-model.md) | Sight, hearing, memory, attention, witness reports |
| 7 | [Police AI and wanted ladder](07-police-ai-wanted.md) | Gameplay heat system, non-glorifying depiction, response ladder |
| 8 | [Dependencies and interfaces](08-dependencies-interfaces.md) | Data from World Gen; APIs from Traffic and Chief Architect |
| 9 | [Milestones](09-milestones.md) | Phased work after the repo and engine are ready |

## Scope and ownership

Owned paths (once in repo): `/docs/npc/`, `/Source/NPC/`, `/Source/Police/`.

This pass is design only. Source skeletons are **deferred** until the Chief Architect publishes engine, module layout, and coding conventions. No implementation, build, or test work is claimed.

## Key decisions (v0.1)

- A **data-oriented crowd core** simulates the living city at scale. A smaller set of **hero agents** (full animation, richer brains) exists only near the player or in authored moments. Both share the same behavioural and navigation contracts.
- **Utility scoring** selects the current activity. Short **task graphs / behaviour trees** execute it. Daily **schedules** bias utility; they do not hard-lock behaviour.
- **Jaywalking and informal mid-block crossing** are default Dhaka street behaviour, not edge cases. Sidewalks are preferred when clear; a blocked or missing sidewalk makes the carriageway a normal, costed option.
- Five **LOD tiers** (Hero, Simulated, Proxy, Flow, Culled) keep large counts affordable. Perception, animation, and avoidance all degrade with tier.
- **Rickshaw pullers** are a joint concern with Vehicle/Traffic: human behaviour and fare/idle logic live here; vehicle motion lives there.
- **Police and wanted level** are a gameplay pressure / fail-state system. Depiction is procedural and non-glorifying: detention-first, no real-world unit branding, no hero-cop fantasy, civilians are not props for violence.
- All typal data (roles, schedules, densities, gap-acceptance) is **data-driven** so World Gen zones and time-of-day can retune the city without code changes.

## Open questions

See also the lists at the end of each document. The blockers for the next pass:

1. Engine, module layout, and coding conventions (Chief Architect).
2. Frame-time and memory budgets, and a target peak pedestrian count.
3. Single-player vs any networked play (wanted, witnesses, and schedules all change).
4. Ownership split for rickshaw pullers (and CNG/bus drivers) with Vehicle/Traffic.
5. World Gen nav schema: sidewalk graph, crossings, POIs, zones, density maps, coordinate units.
6. Time, weather, and audio/event-bus ownership.
7. Player fantasy and tone (sandbox heat vs denser social sim), including how prayer times, informal work, and class difference are represented — needs a sensitivity pass, not caricature.
8. Wanted fail states (detention, release, hospital) and whether any informal "negotiate" option exists; default design does **not** treat that as comedy.

## Repo survey (read-only, this pass)

`github.com/ssakib04/dhaka-open-world` is public. A local read-only clone exists at `/workspace/npc-ai/dhaka-open-world` and was not modified for this draft.

At survey time the repository contained only `README.md` (`# dhaka-open-world`) on `main` at `aba363ccd28e96ad1063569a726ce4182313d182`. There was no `feature/npc-ai` branch, no `/Source`, no `/docs`, no architecture or convention docs, and no navigation-data interfaces. Language and engine are unset. No issues or pull requests were open.

