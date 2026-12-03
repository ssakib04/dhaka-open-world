# TECHNICAL_DECISIONS.md — Dhaka Open World

ADR log. Status values: **Proposed** (not binding), **Accepted** (binding), **Superseded**.
Owner of this file: Chief Architect. Any agent may propose an ADR via PR; only the Architect accepts.
Draft dated 2026-12-04. Evidence was read from official pages on that date (URLs in each ADR).

## Facts vs assumptions (read first)

| Item | Status |
|---|---|
| Repo `ssakib04/dhaka-open-world` was **empty** when inspected (no commits, no main, no docs) | FACT (cloned 2026-12-04) |
| Game: original, geographically accurate open-world Dhaka; GTA-VI-class *quality reference* (not copied); first area Mirpur 10/11, Pallabi, Agargaon | FACT (CTO brief) |
| Team = AI agents committing via git (Gameplay, WorldGen, QA/Perf, Vehicle/Traffic, NPC, EnvArt, Geo Researcher, Story/Mission, Audio) | FACT (CTO brief) |
| Dev hardware | **UNKNOWN — OPEN QUESTION.** ASSUMPTION A1: Windows 11 PC, 6–8 core CPU, **16–32 GB RAM**, mid-range GPU (RTX 3060/4060 or RX 6600 XT class, 8 GB VRAM), NVMe SSD |
| CI hardware | **UNKNOWN.** ASSUMPTION A2: at least one Windows runner (self-hosted, ideally with a GPU) plus cheap Linux runners for engine-agnostic code |
| Milestone 2 scope | **Not documented.** ASSUMPTION A3 (Proposed): see ARCHITECTURE.md §6 |
| Revenue/funding & distribution plan | **UNKNOWN.** ASSUMPTION A4: pre-revenue, PC-first, no console target before M5 |
| Real-world ethics/IP (real brands, signage, landmarks) | **DECIDED 2026-12-04 (Owner, via CTO):** real Dhaka brands and landmarks are allowed (Q1 closed) |

---

## ADR-001 — Game engine: Unreal Engine 5 (C++), gated by a 2-week hardware spike

- **Status:** Proposed (→ Accepted if spike S-0 passes; see Gate below)
- **Date:** 2026-12-04
- **Deciders:** Chief Architect; CTO to confirm; Owner (Sakib) to confirm licence/hardware.

### Context
Needs: dense open-world city, large streamed world, crowds + traffic (thousands of cheap agents), drivable vehicles, high visual fidelity, small team of AI agents working text-first through git and headless tooling, mid-range hardware (A1).

### Options considered
| | UE5 | Unity 6 + DOTS | Godot 4 | O3DE |
|---|---|---|---|---|
| Open-world streaming | **World Partition**: single persistent level in grid cells, auto distance streaming, One-File-Per-Actor, HLODs, commandlet builders ([WP docs]) | Scene streaming + DOTS subscenes; assemble yourself | No built-in equivalent to WP (not verified this session) | Level streaming limited; smaller ecosystem (not verified) |
| Dense geometry / lighting | **Nanite + Lumen + VSM** in-box; need DX12/SM6 + RTX 2000 / RX 6000 / Arc A-series or newer ([UE specs]) | HDRP/URP; no Nanite equivalent in-box (not verified) | Forward+/Mobile renderers; far lower ceiling for city-scale photoreal | Atom renderer; DX12/Vulkan, 6 GB VRAM recommended ([O3DE reqs]) |
| Crowds/traffic | **MassEntity/MassGameplay + Mass Avoidance** (data-oriented) ([Mass docs]) | **Entities (DOTS) 1.3** — strong, but package pairs with 2022.3/2023.3+ ([Entities]) | Must hand-roll | Must hand-roll |
| Large worlds | **LWC (double-precision positions)** ([LWC docs]) | Floating origin by hand | Double-precision build option (not verified) | Not verified |
| Procedural tooling | **PCG framework** incl. GPU processing, biomes, shape grammar ([PCG docs]) | Third-party | Third-party/GDScript | Limited |
| Vehicles / nav | Chaos Vehicles, NavMesh, Mass-compatible nav (docs landing page could not be fetched; claim from background knowledge — verify at spike) | Wheel Colliders/Unity Physics; third-party | VehicleBody3D (basic) | Basic |
| Text-first/headless | C++, Python editor scripting, commandlets, Automation, UAT cook/build headless (background knowledge; verify in spike) | C# text assets (YAML scenes), batchmode | **Best**: text scenes (.tscn), tiny, CLI | C++/Python, CMake, text-based |
| Binary assets in git | Heavy: .uasset/.umap binary → LFS or Perforce | Moderate (YAML+meta; art still binary) | Light | Moderate |
| Hardware floor | Epic recommends 32 GB RAM, 8 GB+ VRAM, DX12 GPU; 12–16 cores practical for local compile ([UE specs]) | Editor min 8 GB RAM ([Unity reqs]) | Editor 4 GB / rec. 8 GB ([Godot reqs]) | Min 16 GB RAM, 6 GB VRAM rec., 32 GB rec. ([O3DE reqs]) |
| Licence | Free <$1M revenue; 5 % royalty on lifetime gross above $1M; Epic Store sales royalty-free; source access ([UE licence]) | Personal free <$200K revenue/funding; Pro $210/mo ($2,310/yr) per seat above that ([Unity plans]) | MIT, no royalty ([Godot licence]) | Apache-2.0 (background knowledge) |

### Decision
Adopt **Unreal Engine 5.x (C++ + Python tooling)** as the runtime/editor, **pinned to one exact version at spike S-0** (docs viewed show 5.9). Wrap it with an **engine-agnostic core** (see ADR-002) so ~50–60 % of logic (road graph, tile pipeline, traffic/NPC decision logic, save schema, mission graph) is testable without the engine and survives an engine switch.

### Why UE5 over the others
1. The three hardest parts of the brief — city-scale streaming (World Partition), dense detailed urban geometry (Nanite), crowds (Mass) — ship in-box and are documented; in the others we'd build them.
2. Procedural world generation from GIS data is a core pipeline; PCG + Python editor scripting + World Partition builder commandlets support batch/headless generation.
3. Licence is free through the first $1M, matching a pre-revenue project (A4).

### Why not the others
- **Unity DOTS**: strongest alternative for crowds and text-friendly assets; loses on in-box high-fidelity rendering and world streaming; Pro licence needed once revenue/funding > $200K.
- **Godot 4**: best for agents/text/git and lowest hardware needs, lowest cost; but GTA-class urban fidelity, streaming and crowds all become custom engine work. **Fallback** if spike fails hard on hardware.
- **O3DE**: open source, C++/CMake; smaller ecosystem and tooling maturity, thin crowd/vehicle stack. Not recommended.
- Others (Stride, Flax, custom engine): not evaluated in depth; a custom engine is out of scope for a small agent team.

### Negative consequences / risks (also in ARCHITECTURE.md §9)
- Mid-range GPU + Lumen/Nanite/VSM at city density is the single biggest perf risk. Lumen/Nanite require RTX-2000/RX-6000-class or newer ([UE specs]); anything older forces a no-Lumen fallback.
- Editor/compile heavy (32 GB RAM recommended, 12–16 cores for practical local compile).
- Binary-asset workflow is unfriendly to git; mitigations in ADR-004.
- Agents cannot use the editor GUI: all content ops must be scriptable (ADR-005).

### Gate (spike S-0, ≤ 2 weeks, owner: QA/Perf + Architect)
Accept ADR-001 only if on assumed hardware A1: (a) empty open-world template cooks and runs headless in CI; (b) 1 km² placeholder city block with ~2,000 Nanite meshes holds ≥ 30 fps @1080p with Lumen on (or ≥ 60 fps with the fallback lighting path); (c) Mass sim of 2,000 pedestrians + 200 vehicles holds ≥ 30 fps; (d) a Python editor script and a `-nullrhi` automation test run in CI. Otherwise re-open: fallback = UE5 with Lumen/Nanite off (scalability tier) or Godot 4 (ADR to be written).

### Sources (all accessed 2026-12-04)
- [UE specs] https://dev.epicgames.com/documentation/en-us/unreal-engine/hardware-and-software-specifications-for-unreal-engine
- [WP docs] https://dev.epicgames.com/documentation/en-us/unreal-engine/world-partition-in-unreal-engine
- [Mass docs] https://dev.epicgames.com/documentation/en-us/unreal-engine/mass-entity-in-unreal-engine
- [LWC docs] https://dev.epicgames.com/documentation/en-us/unreal-engine/large-world-coordinates-rendering-in-unreal-engine-5
- [PCG docs] https://dev.epicgames.com/documentation/en-us/unreal-engine/procedural-content-generation-framework-in-unreal-engine
- [UE licence] https://www.unrealengine.com/en-US/license
- [Unity reqs] https://docs.unity3d.com/6000.0/Documentation/Manual/system-requirements.html
- [Entities] https://docs.unity3d.com/Packages/com.unity.entities@1.3/manual/index.html
- [Unity plans] https://unity.com/products/compare-plans
- [Godot reqs] https://docs.godotengine.org/en/stable/about/system_requirements.html
- [Godot licence] https://godotengine.org/license/
- [O3DE reqs] https://docs.o3de.org/docs/welcome-guide/requirements/
- Not verifiable via fetch (pages returned only a table of contents): Chaos Vehicles overview, Automation System, MassGameplay overview, City Sample. Claims relying on these are marked "background knowledge".

---

## ADR-002 — Engine-agnostic core + thin UE adapters
- **Status:** Proposed · **Date:** 2026-12-04
- **Decision:** Pure C++20 libraries under `Libs/` (no `#include "CoreMinimal.h"`): `dow_core` (math, ids, CRS), `dow_roadgraph`, `dow_tile`, `dow_traffic_logic`, `dow_npc_logic`, `dow_save`, `dow_mission`. UE plugins under `Plugins/Dow*` adapt them. Built by CMake for Linux CI + wrapped as UE modules.
- **Rationale:** testable in seconds on cheap Linux runners without a GPU/engine; text-only code is ideal for AI agents; reduces engine lock-in.
- **Consequence:** some duplication of math types; adapter layer must stay thin (enforced by include-lint in CI).

## ADR-003 — Data-driven world: GIS → road graph + world tiles → UE (generated, not hand-placed)
- **Status:** Proposed · **Date:** 2026-12-04
- **Decision:** Source of truth for geography is text data (GeoJSON/JSON + schemas in `Data/schemas/`). A Python pipeline (`Tools/worldgen`) produces `RoadGraph` and `WorldTile` files; UE import is automated (PCG + editor Python). Hand-authored content is overlays only.
- **Rationale:** geographic accuracy, reproducibility, agent-friendly diffs, small repo.
- **Risk:** OpenStreetMap data is ODbL (attribution + share-alike for derived databases) — **Accepted by Owner 2026-12-04 (Q2 closed):** attribution and share-alike obligations apply; the Geo Researcher's provenance/licence manifest tracks them. Dhaka OSM completeness/quality is unknown until the Geo Researcher audits it.

## ADR-004 — Source control & binary assets
- **Status:** Proposed · **Date:** 2026-12-04
- **Decision:** Git + Git LFS (`*.uasset *.umap *.png *.tga *.exr *.fbx *.wav *.ogg *.bnk`). Generated artifacts (tiles, cooked data, derived textures) are **not** committed; they are reproduced by pipeline from `Data/` + `Tools/`. Raw large source assets live outside git (object storage) with a checksummed manifest in `Data/assets-manifest.json`. Enable UE One-File-Per-Actor; no Blueprint logic (ADR-005).
- **Rationale:** keeps clone small; binary merge conflicts avoided by single-owner paths (ARCHITECTURE.md §4).
- **Decided 2026-12-04 (Owner, via CTO; Q3 closed):** stay within the FREE GitHub LFS limits, no paid storage. Design for a small LFS footprint: generate assets procedurally, keep binaries minimal, never commit large generated artifacts, keep large raw sources outside git with a checksummed manifest. Budget and a CI size check for LFS usage are Proposed; if the free quota is threatened, escalate to the Owner rather than buying storage.
- **Still open:** dev/CI hardware, M2 scope, fps and platform targets (asked of the Owner via CTO).

## ADR-005 — Agent-friendly authoring rules
- **Status:** Proposed · **Date:** 2026-12-04
- **Decision:** (1) Gameplay/system logic in C++ only; Blueprints limited to thin data/asset subclasses created by scripts; (2) all content creation/modification via Python editor scripts or commandlets in `Tools/`; (3) config via `.ini`, DataTables from CSV/JSON, DataAssets generated by scripts; (4) every module has headless automation tests (`-nullrhi`) and engine-free unit tests; (5) CI is the only gate to merge.
- **Rationale:** binary `.uasset` can't be reviewed in diffs; scripts are.

## ADR-006 — Simulation LOD for crowds and traffic
- **Status:** Proposed · **Date:** 2026-12-04
- **Decision:** Three tiers: **Mass-simulated lightweight agents** (far, no skeletal mesh; instanced meshes/ISM), **medium** (animated crowd, simplified collision), **full actors** (near player: full behaviour/physics). Traffic runs on lane-graph logic (not physics) until promoted near the player to Chaos vehicles. Budgets in INTEGRATION_GUIDELINES.md §7.
- **Rationale:** the only way to hit density on mid-range hardware.

## ADR-007 — Coordinate system and units
- **Status:** Proposed · **Date:** 2026-12-04
- **Decision:** Source CRS WGS84 (EPSG:4326). World CRS = local ENU tangent plane in **metres**, origin at a fixed anchor (Proposed: Mirpur 10 roundabout, exact lat/lon from Geo Researcher), axes X=East, Y=North, Z=Up, stored as float64. UE maps to cm with Y flipped as needed in **one** adapter (`DowCore::CoordAdapter`). UTM 46N (EPSG:32646) may be used for precision cross-checks. LWC enabled.

## ADR-008 — Tests & CI tiers
- **Status:** Proposed · **Date:** 2026-12-04
- **Decision:** T0 lint/schema validation (Linux, <2 min) → T1 engine-free unit tests (Linux) → T2 UE headless automation `-nullrhi` (Windows) → T3 nightly perf capture on GPU runner vs budgets → T4 weekly full cook. PRs must pass T0–T2.

## Template for new ADRs
```
## ADR-NNN — Title
- Status: Proposed|Accepted|Superseded by ADR-X   Date: YYYY-MM-DD
- Context / Decision / Rationale / Consequences / Sources
```

## ADR-009: Free-only constraint (Proposed, driven by Owner decision 2026-12-04)
- **Context:** The Owner decided (2026-12-04, relayed by the CTO): no paid anything: no paid Git LFS, tools, assets or engines. Real Dhaka brands and landmarks are allowed; OSM ODbL is accepted; all agents commit to their own feature branches and open PRs into develop, and nothing merges to main without review.
- **Decision:**
  1. Engine: UE5 is free to use below the royalty threshold (5% royalty only above $1M gross revenue per product, per Epic's published terms as read on 2026-12-04; re-verify the licence text at the S-0 spike). Godot 4 (MIT) remains the zero-cost fallback.
  2. Assets: no paid Fab/Marketplace or third-party paid assets. Use only own/procedurally generated assets, free-licence assets with the licence recorded in a provenance manifest (`Data/assets-manifest.json`), or Epic's free content where its licence permits.
  3. Git LFS: stay within the free GitHub LFS storage/bandwidth quota. Keep the LFS footprint small: generate assets, minimise binaries, never commit large generated artifacts. If free LFS proves insufficient, keep large binaries OUT of git (reproducible download/generation scripts with checksummed manifests) and revisit ADR-004 (this ADR supersedes the earlier suggestion of Perforce or paid storage).
  4. Tools/CI: only free tooling (GitHub Actions free tier for public repos, open-source tools). GPU CI runners and Windows UE builds may not be available free, so GPU-dependent tests (T3) may run on the Owner's local hardware or be deferred; this is a risk to be resolved at the S-0 spike.
- **Consequences:** Art fidelity is limited to what can be generated or freely licensed; CI and build time are constrained; the S-0 spike must also verify that a headless UE5 build/cook and the test tiers can run within free resources.
- **Open:** dev/CI hardware, M2 scope, fps and platform targets (asked of the Owner via the CTO).
