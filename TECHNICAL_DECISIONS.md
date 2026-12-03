# TECHNICAL_DECISIONS.md — Dhaka Open World

ADR log. Status values: **Proposed** (not binding), **Accepted** (binding), **Superseded**.
Owner of this file: Chief Architect. Any agent may propose an ADR via PR; only the Architect accepts.
Rev 3 — 2026-12-04 (Owner answers folded in: 8 GB Mac, no second PC, Mac+Windows demo, Godot 4 approved pending S-0; ADR-010 added). Rev 2 superseded rev 1, which assumed a Windows 11 + 8 GB-VRAM GPU PC. Evidence was read from official pages on that date (URLs in each ADR); anything not read from an official page is marked **[unverified]** or **[third-party]**.

## Facts vs assumptions (read first)

| Item | Status |
|---|---|
| Repo `ssakib04/dhaka-open-world` was empty when first inspected; docs now live on `feature/architecture` (PR #2) | FACT |
| Game: original, geographically accurate open-world Dhaka; GTA-VI-class *quality reference* (not copied); first area Mirpur 10/11, Pallabi, Agargaon | FACT (CTO brief) |
| Team = AI agents committing via git (Gameplay, WorldGen, QA/Perf, Vehicle/Traffic, NPC, EnvArt, Geo Researcher, Story/Mission, Audio) | FACT |
| **Dev machine = MacBook Air M2** (macOS, Apple silicon, integrated GPU, unified memory, fanless → thermally throttles) | FACT (Owner, via CTO: "i'm using a mac air m2") |
| Owner decisions (2026-12-04): real Dhaka brands/landmarks allowed; ODbL accepted; **everything free** (no paid LFS/tools/assets/engines); stay within free Git LFS limits; PRs into `develop`, nothing to `main` without review | FACT (Owner, via CTO) |
| **A1 — Dev hardware:** MacBook Air M2 with **8 GB unified RAM** (Owner: "My Mac has 8 GB RAM"); only machine available (Owner: "No, only the Mac"). macOS version and free disk **still UNKNOWN** (Q4b) | FACT (RAM, single machine) / UNKNOWN (macOS, disk) |
| **A2 — CI:** free GitHub-hosted runners only (public repo ⇒ standard runners free). No GPU runners. GPU/perf tests run locally on the Owner's Mac | ASSUMPTION (consistent with free-only) |
| **A3 — Milestone 2 scope:** see ARCHITECTURE.md §6 (reduced vs rev 1) | ASSUMPTION (Proposed) |
| **A4 — Business:** pre-revenue, free-only, Mac-first dev; **M2 demo ships on Mac and Windows** (Owner: "Demo on Mac and Windows"). Windows cannot be measured locally → ADR-010 | FACT (platforms) / ASSUMPTION (rest) |
| Target fps / resolution: **30 fps at 1280×720 internal render, upscaled** | PROPOSED (for Owner to confirm) |

**Answered by Owner (2026-12-04, relayed by CTO, quoted):** Q4 RAM = "My Mac has 8 GB RAM"; Q5 second PC = "No, only the Mac"; Q6 demo platform = "Demo on Mac and Windows"; engine = "Yes, Godot 4 approved pending the S-0 spike".
**Still open:** Q4b — macOS version and free disk space (Apple menu → About This Mac; Finder/Storage); needed before pinning Godot/Xcode versions and sizing the local cache.

---

## ADR-001 — Game engine: Godot 4 (primary), UE5 kept as conditional alternative; gated by spike S-0

- **Status:** **Accepted-by-Owner, pending spike S-0** (rev 3; rev 2 was Proposed; **changed from rev 1 "UE5"**) · **Date:** 2026-12-04
- **Deciders:** Chief Architect (recommends); Owner approved Godot 4 pending S-0 ("Yes, Godot 4 approved pending the S-0 spike", relayed by CTO). Binding for planning; becomes fully Accepted only when S-0 passes, and is re-opened if S-0 fails.

### Context
Hardware is a fanless M2 MacBook Air with 8 GB RAM (Owner-confirmed), everything must be free, CI is free GitHub runners, the team is AI agents working text-first through git, and free Git LFS is small (10 GiB storage + 10 GiB/month bandwidth). The brief asks for a dense open-world Dhaka at a GTA-class quality *reference*; on this hardware the achievable fidelity ceiling is set by the Mac, not by the engine.

### Evidence (official sources, read 2026-12-04)
**UE5 on Apple silicon**
- Epic's macOS page lists: **minimum 16 GB RAM**, recommended Apple Silicon **M3 + 32 GB or more**; minimum OS Sonoma 14.5 (UE 5.8); Xcode 26.0+ (26.4 not compatible). Lumen software RT: M1+. **Nanite and Virtual Shadow Maps: M2+ ("Beta support")**. Lumen hardware RT / MegaLights: M2+ ("Experimental"). — https://dev.epicgames.com/documentation/unreal-engine/macos-development-requirements-for-unreal-engine
- Epic: Nanite on Mac needs the **SM6 Metal RHI, which requires macOS 15+**; M1 will not be supported for Nanite; Metal Shader Converter is "Experimental". — https://www.unrealengine.com/en-US/tech-blog/bringing-unreal-engine-on-macos-up-to-feature-parity-with-windowsprogress-report (Jan 2025)
- Lumen's stated primary target is 60 fps open worlds on next-gen **consoles**; 8 ms for GI+reflections at 1080p on consoles at Epic scalability. An M2 Air is far below console class. — https://dev.epicgames.com/documentation/en-us/unreal-engine/lumen-technical-details-in-unreal-engine
- Forward Shading renderer exists as a lighter path (MSAA/TAA; no screen-space SSR/SSAO/contact shadows; fewer material samplers). — https://dev.epicgames.com/documentation/en-us/unreal-engine/forward-shading-renderer-in-unreal-engine
- Install size: [third-party] ≈ 28–30 GB minimal engine (≈ 11.6 GB download, ~11 min), up to > 100 GB with extras; launcher wants roughly double free space during install; building from source ≈ 215 GB [third-party]. Source access needs an Epic↔GitHub account link and invitation to the private `EpicGames` org (official). — https://www.unrealengine.com/en-US/ue-on-github ; https://unreal-engine.org/download.html [third-party mirror] ; https://note.com/zfs/n/n860a57e2f467 [third-party]
- Practical reports [third-party]: a UE 5.7 user on an **8 GB M2** got 1–10 fps in a near-empty level until disabling Nanite, VSM and hardware RT; 8 GB "fine for compiling and testing" but "too low" for multitasking; 16 GB "a HUGE difference"; fanless Airs throttle under sustained load. — https://forums.unrealengine.com/t/how-to-optimize-engine-performance-in-the-editor/2674773 ; https://www.reddit.com/r/unrealengine/comments/17lvmrd/unreal_5_on_mac/
- Free GitHub runners (public repo): macOS arm64 = **3 vCPU (M1), 7 GB RAM, 14 GB SSD**; Linux x64 = 4 CPU/16 GB/14 GB; job limit 6 h; 5 concurrent macOS jobs on Free plan; 500 MB artifact storage; 10 GB cache/repo. — https://docs.github.com/en/actions/reference/runners/github-hosted-runners ; https://docs.github.com/en/actions/reference/limits
  ⇒ UE (≥ 30 GB install, ≥ 16 GB RAM min on Mac) **cannot be installed or run on a free GitHub runner**. UE headless cook/build in CI is not possible for free; only self-hosted (the Owner's own Mac) would work.
- Not verified this session **[unverified]**: Mass, Chaos Vehicles, PCG (incl. GPU PCG) and World Partition behaviour/perf on Mac (CPU-side systems are expected to work but Epic's Mac page lists only the rendering features above); real shader-compile and cook times on an M2 Air.

**Godot 4**
- MIT licence; no royalty. — https://godotengine.org/license/
- **Native Metal driver** (Forward+ and Mobile renderers) for all Apple-silicon Macs since 4.4, "significantly faster" than MoltenVK, but docs still label it **experimental**; MoltenVK fallback; MetalFX upscaling option. — https://docs.godotengine.org/en/4.6/engine_details/architecture/internal_rendering_architecture.html ; https://godotengine.org/releases/4.4/
- Requirements: editor min 4 GB RAM / recommended 8 GB; Forward+ needs Vulkan-1.0-class (Metal on Mac) integrated GPU; exports 2–4 GB RAM. — https://docs.godotengine.org/en/stable/about/system_requirements.html
- Current stable is **4.7.x** (docs 4.7; release 4.7.2-stable available). **Verified on the box today:** the 78 MB Linux x86_64 build runs `--headless --path … -s script.gd` and printed its result (exit 0); official CLI docs list `--headless`, `--check-only`, `--import`, `--export-release/--export-pack`. — https://docs.godotengine.org/en/stable/tutorials/editor/command_line_tutorial.html
- Large worlds: Godot docs say single precision is fine for on-foot open worlds **up to 8192 × 8192 m around the origin**; LWC (`precision=double`) needs a custom engine build and is not needed for Mirpur-scale. — https://docs.godotengine.org/en/stable/tutorials/physics/large_world_coordinates.html
- Jolt physics integrated in 4.4 (was "experimental" at that release; status in 4.7 **[unverified]**). MultiMesh draws up to millions of instances in one draw; GDExtension/C++ can fill instance buffers directly. — https://godotengine.org/releases/4.4/ ; https://docs.godotengine.org/en/stable/tutorials/performance/using_multimesh.html
- No built-in World-Partition-like streamer, crowd framework or production vehicle stack (from background knowledge **[unverified]**) → we build them on our engine-free core (ADR-002/003/006).
- Text-first: `.tscn`/`.tres` scenes/resources are text; project files diff and merge well (background knowledge).

**Unity 6 / DOTS**
- Personal is free only while revenue+funding < $200K; Pro $210/mo ($2,310/yr) required above that — free today, a paid cliff later. — https://unity.com/products/compare-plans
- Editor supports Apple silicon macOS (Big Sur+) with Metal; editor min 8 GB RAM recommended. — https://docs.unity3d.com/6000.0/Documentation/Manual/system-requirements.html
- Entities (DOTS) 1.3 supports 2022.3 LTS / 2023.3+. — https://docs.unity3d.com/Packages/com.unity.entities@1.3/manual/index.html
- Closed source, proprietary licence/ToS; CI needs licence activation **[unverified]**. Strong for crowds, but closed and tied to a vendor account; less text-first than Godot.

**O3DE**
- macOS support is **"experimental"**, Apple silicon only, needs macOS 15+, full Xcode + Metal Toolchain; min 16 GB RAM, 6 GB VRAM recommended. — https://docs.o3de.org/docs/welcome-guide/requirements/ → **rejected** on this hardware.

**Other free options** (not evaluated in depth): Stride, Flax, Bevy/custom engines — too small ecosystems / too much engine work for an agent team; not recommended.

### Options matrix (this hardware, free-only)
| Criterion | Godot 4.7 | UE5 (Nanite/Lumen **off**, lighter config) | Unity 6 + DOTS | O3DE |
|---|---|---|---|---|
| Runs acceptably on M2 Air with 8 GB | **Yes (editor min 4 GB)** | **No** (Epic min 16 GB; reports of 1–10 fps) | Probably (8 GB rec.) | No |
| Runs with 16 GB | Yes, comfortably | Yes, lighter config only | Yes | Experimental |
| Key engine selling points usable on M2 | n/a (none needed) | **Nanite/Lumen/VSM are Beta/experimental on M2 and should be off** ⇒ UE loses most of its advantage; keeps WP/PCG/Mass (unverified on Mac) | DOTS/Burst on Apple silicon [unverified] | — |
| Free CI (headless build/test) | **Yes: 78 MB binary, Linux + macOS runners** | **No** (disk/RAM) | Needs licence activation [unverified] | No |
| Binary size in git/free LFS (10 GiB) | Small, text scenes | Large `.uasset/.umap` binaries | Medium | Medium |
| Agent workflow (text, CLI, scripts) | **Best** (GDScript/C++ GDExtension/JSON, CLI, headless) | Heavy GUI/editor Python, binary assets | OK | OK |
| Licence/cost | MIT, $0 | Free <$1M then 5% royalty | Free <$200K then Pro | Apache-2.0 [unverified] |
| Open-world streaming / crowds / vehicles | Build ourselves (on core libs) | In-box (WP/Mass/Chaos) | DOTS in-box; streaming DIY | DIY |
| Visual ceiling | Moderate (Forward+/Mobile via Metal) | Higher *only* with features this Mac can't run | Moderate–high | — |

### Decision
**Adopt Godot 4.x (latest 4.7.x stable, exact patch pinned at S-0) as the runtime/editor**, GDScript for glue, **C++ (GDExtension via godot-cpp + our engine-free `libs/`) for hot simulation paths** (traffic, crowds, tile streaming). Keep the architecture engine-agnostic (ADR-002) so a later switch to UE5 on stronger hardware remains possible.
**UE5 is conditional only (rev 3).** Owner answers: 8 GB RAM and no second PC, so UE5 is not viable now (Epic minimum 16 GB on Mac). Re-open only if the Owner later gets a Mac with ≥16 GB (or a second capable PC) *and* wants UE-class fidelity; the lighter UE config (forward shading, Nanite/VSM off, Lumen software or off, baked/stationary lighting) would then be spiked on that machine.

### Why the answer changed from rev 1
Rev 1 chose UE5 because Nanite, Lumen, World Partition and Mass came in-box on a Windows PC. On an M2 Air: (1) Epic's own minimum is 16 GB RAM and Nanite/VSM are Beta and Lumen HW RT experimental on M2; the right config turns them off, removing most of UE's edge; (2) UE cannot be installed or run on free CI runners; (3) free LFS (10 GiB) is easily exhausted by `.uasset` binaries; (4) a fanless Air throttles under UE editor + shader-compile load.

### Negative consequences / risks
- We must build tile streaming, crowd sim and vehicle controllers ourselves (mitigated by `libs/` engine-free logic and a small M2 scope).
- Godot's Metal driver is flagged experimental; Jolt integration maturity unverified; Godot lacks a large-scale open-world reference project.
- Lower out-of-box visual fidelity; "GTA-VI quality" cannot be a target for M2 on this hardware under either engine.
- Godot 4.x C++ GDExtension ABI/version churn → pin version.

### Gate — spike S-0 (≤ 2 weeks; owner: QA/Perf + Architect). Run on the Owner's M2 Air (record RAM, macOS, heat-soaked results)
Fully accept ADR-001 (Godot) only if **all** hold (Owner has pre-approved Godot pending this gate):
1. `godot --headless --check-only/--import/--export-pack` and an engine-free unit-test suite run green on free GitHub **ubuntu-latest** and **macos-latest (arm64)** runners (workflow committed; link to run).
2. A placeholder 500 m × 500 m scene (≥ 600 box buildings via MultiMesh/instancing, one terrain/road mesh, directional light, baked or simple lighting) renders at **≥ 30 fps at 1280×720 internal** on the M2 Air after a **15-minute heat-soak** (throttled state), Metal driver, Forward+ or Mobile (record which).
3. 400 instanced pedestrians (statistical LOD) + 60 animated + 30 simulated vehicles: game-thread logic ≤ 8 ms measured on the same run.
4. Tile streaming: load/unload a 256 m tile (from the WorldTile contract) with no frame > 50 ms.
5. Editor stays responsive: editor RAM ≤ 3 GB for the scene above and total system memory pressure stays out of "red" with editor + browser + one agent tool open (**8 GB Mac, confirmed**).
6. Windows path (ADR-010): the same project exports for Windows on a free `windows-latest` runner and the headless smoke scene runs there (workflow committed; link to run).
If 1 fails ⇒ CI plan falls back to engine-free tests only. If 2–3 fail ⇒ shrink M2 scope (ARCHITECTURE.md §6) before switching engines. **S-0b (UE lighter config) is dropped** while the Owner has only an 8 GB Mac; run it only if the hardware changes (≥16 GB). If criterion 1 or 6 fails ⇒ CI falls back to engine-free tests for that OS.

---

## ADR-002 — Engine-agnostic core + thin engine adapters
- **Status:** Proposed · **Date:** 2026-12-04 (rev 2: adapters are now Godot GDExtension/GDScript)
- **Decision:** Pure C++20 libraries under `libs/` (no engine headers, no `godot-cpp`): `dow_core` (math, ids, CRS), `dow_roadgraph`, `dow_tile`, `dow_traffic_logic`, `dow_npc_logic`, `dow_save`, `dow_mission`. Engine adapters live in `extensions/<module>/` (GDExtension, C++) and `game/modules/<module>/` (GDScript/scenes). Libs are built with CMake and unit-tested on free Linux and macOS arm64 runners.
- **Rationale:** testable without the engine or a GPU; text-only code is ideal for AI agents; keeps the engine swappable (UE5 later).
- **Consequence:** slight duplication of math types; adapters must stay thin (include-lint in CI).

## ADR-003 — Data-driven world: GIS → road graph + world tiles → engine (generated, not hand-placed)
- **Status:** Proposed · **Date:** 2026-12-04
- **Decision:** Geography source of truth is text data (GeoJSON/JSON + schemas in `data/schemas/`). A Python pipeline (`tools/worldgen`) produces `RoadGraph` and `WorldTile` files; the Godot importer (`game/modules/world`) turns tiles into scenes at load time or build time. Hand-authored content is overlays only.
- **Rationale:** geographic accuracy, reproducibility, agent-friendly diffs, tiny repo (generated tiles are not committed).
- **Data licence:** OpenStreetMap ODbL **accepted by Owner** (attribution + share-alike for derived databases; credits must ship in-game and in `ASSET_SOURCES_AND_LICENSES.md`). Dhaka OSM completeness is unknown until the Geo Researcher audit.

## ADR-004 — Source control & binary assets (free Git LFS only)
- **Status:** Proposed · **Date:** 2026-12-04 (rev 2)
- **Facts:** GitHub Free LFS = **10 GiB storage + 10 GiB bandwidth per month**; every pushed version of a file counts again in storage; **GitHub Actions downloads of LFS files count against bandwidth**; with a $0 budget, LFS is blocked for the rest of the month once exceeded. — https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-storage-and-bandwidth-usage
- **Decision:** (1) Default to **no LFS**: prefer text formats (`.tscn/.tres/.gd/.json/.glb` small) and generated assets. (2) LFS only for a short allow-list of small, rarely-changing binaries (`*.png *.ogg *.glb` above 1 MB); hard repo budget **≤ 2 GiB LFS storage** (20 % of free quota; QA enforces in CI via a size check). (3) CI jobs set `GIT_LFS_SKIP_SMUDGE=1`; tests use generated placeholders, never LFS assets. (4) Large/raw sources (DEM, imagery, audio masters) live **outside git** (reproducible download/generation scripts + checksummed manifest `data/assets-manifest.json`). (5) Generated artifacts (tiles, imports, exports) are never committed. (6) If 2 GiB is ever exceeded, stop adding binaries and revisit this ADR; no paid storage.
- **Supersedes:** rev 1's suggestion of Perforce/paid storage.

## ADR-005 — Agent-friendly authoring rules
- **Status:** Proposed · **Date:** 2026-12-04 (rev 2: engine-neutral)
- **Decision:** (1) Gameplay/system logic in code (GDScript for glue, C++ in `libs/` + GDExtension for hot paths); no logic in hand-edited scenes; (2) scenes/resources are authored as text (`.tscn/.tres`) or **generated by scripts** in `tools/`; (3) config via `.cfg/.json`; data tables as JSON/CSV; (4) every module has engine-free unit tests and headless engine smoke tests (`godot --headless`); (5) CI is the only gate to merge.
- **Rationale:** reviewable diffs; no GUI-only steps for agents.

## ADR-006 — Simulation LOD for crowds and traffic
- **Status:** Proposed · **Date:** 2026-12-04 (rev 2: no Mass Entity)
- **Decision:** Four tiers: **Statistical** (no entity; counted per lane/sidewalk segment, rendered as MultiMesh billboards/low-poly instances), **Lite** (data-oriented struct-of-arrays in C++, one MultiMesh, no physics), **Animated** (skinned, simple navigation), **Full** (full physics/behaviour near the player). Traffic runs on lane-graph logic (`dow_traffic_logic`) and is promoted to physics vehicles only near the player. Budgets: INTEGRATION_GUIDELINES.md §7.
- **Rationale:** only way to hit density on a throttled fanless Mac.

## ADR-007 — Coordinate system and units
- **Status:** Proposed · **Date:** 2026-12-04 (rev 2)
- **Decision:** Source CRS WGS84 (EPSG:4326). World CRS = local ENU tangent plane in **metres**, origin at a fixed anchor (Proposed: Mirpur 10 roundabout; exact lat/lon from Geo Researcher), axes X=East, Y=North, Z=Up, **float64 in data and libs**. Engine adapter converts to Godot's Y-up, −Z-forward single-precision space in **one place** (`DowCoord`). Because the playable area stays well inside 8192 × 8192 m of the origin, Godot's single precision is sufficient ([docs](https://docs.godotengine.org/en/stable/tutorials/physics/large_world_coordinates.html)); double-precision engine builds are **not** used. If the world grows beyond that, use origin shifting in the adapter.

## ADR-008 — Tests & CI tiers (free runners; GPU tests local)
- **Status:** Proposed · **Date:** 2026-12-04 (rev 2)
- **Decision:**
  - **T0** lint + schema/contract validation + LFS-size check — `ubuntu-latest` (4 CPU/16 GB), < 2 min.
  - **T1** engine-free C++/Python unit + contract tests — `ubuntu-latest` and `macos-latest` (arm64, 3 CPU/7 GB) for Apple-Clang parity.
  - **T2** Godot headless: `--import`, GDScript `--check-only`, headless smoke scene, `--export-pack` — `ubuntu-latest` (no GPU/render). Godot binary cached (≈ 78 MB zip).
  - **T3** perf capture (frame time, memory, hitches) — **local on the Owner's M2 Air**, scripted (`tools/qa/perf_run.sh`), results committed as small JSON; always report heat-soaked numbers.
  - **T4** weekly: macOS arm64 export smoke (`macos-latest`, ≤ 14 GB disk).
  - Constraints to respect: job ≤ 6 h; ≤ 5 concurrent macOS jobs; artifact storage 500 MB; cache 10 GB. PRs must pass T0–T2.
  - **T5 (new, Windows)** — `windows-latest`: engine-free C++ build and tests (MSVC), Godot headless `--import`/`--check-only`/smoke scene, and `--export-release` Windows build as a weekly artifact (see ADR-010). PRs must pass T0–T2; T5 runs on PRs touching `libs/`, `extensions/`, or `game/` once enabled, otherwise nightly.
- **Not available free:** GPU runners; UE5 in any tier.

## ADR-009 — Free-only constraint and Owner decisions
- **Status:** Accepted-by-Owner (recorded) · **Date:** 2026-12-04
- **Decisions (Owner, relayed by CTO):** no paid anything (LFS, tools, assets, engines); stay within free Git LFS limits; if free LFS is insufficient keep large binaries out of git with reproducible download/generation scripts; real Dhaka brands/landmarks allowed; ODbL accepted; agents commit to own feature branches and open PRs into `develop`, nothing merges to `main` without review.
- **Consequences:** engine must be $0 with no royalty cliff in M2–M4 (Godot MIT; UE5 free <$1M and Unity free <$200K also free but not equally viable on this hardware); assets: no paid marketplace content, only own/procedural/free-licence assets with provenance in `ASSET_SOURCES_AND_LICENSES.md` and `data/assets-manifest.json`; CI: free runners only; real brands/landmarks still need accurate depiction notes from the Geo Researcher (no trademark logos copied from copyrighted imagery without a licence note).

## ADR-010 — Windows coverage without a Windows dev machine
- **Status:** Proposed · **Date:** 2026-12-04 (new in rev 3)
- **Context:** Owner: demo ships on Mac **and** Windows; only an 8 GB M2 Air exists; free CI has no GPU. Windows frame-time, GPU-driver and input behaviour therefore **cannot be measured by us**.
- **Decision (all free):**
  1. **Build/test parity in CI (T5):** `windows-latest` free runner (public repo; runner specs to be recorded from the first run **[unverified until the first T5 run]**) builds the engine-free libs and GDExtension with MSVC, runs unit/contract tests, runs Godot headless smoke, and exports a Windows build as a CI artifact. This catches compile errors, path/line-ending/case-sensitivity bugs and missing DLLs, not performance.
  2. **Portable-by-construction rules:** no platform-specific APIs outside `libs/dow_core/platform/`; forward slashes and `res://`/`user://` only; no case-colliding filenames (checked by T0); fixed-timestep simulation so behaviour does not depend on frame rate; deterministic seeds for traffic/crowd.
  3. **Performance on Windows is covered by scaling, not measurement:** budgets are set for the weakest target (8 GB M2 Air, 30 fps, 720p). A Windows machine with an integrated Intel/AMD GPU is expected to be in the same range **[unverified]**; the game ships with quality presets and a resolution-scale setting so lower-end Windows PCs can adjust.
  4. **Community testers (free):** from Milestone 2 onward, publish the CI Windows artifact as a GitHub pre-release; testers run `tools/qa/perf_run` (built-in scripted benchmark that writes a small JSON: CPU/GPU model, OS, RAM, avg/p99 frame time, peak memory) and attach the JSON to a GitHub issue using a template owned by QA/Perf. The Owner recruits testers; no telemetry is sent automatically (opt-in file only).
  5. **Release gate:** no "Windows supported" claim until at least **three** independent tester JSONs on distinct hardware meet the budget or the shortfall is documented.
- **Consequences:** Windows perf risk is accepted and made visible (new risk R15); QA/Perf owns the T5 workflow, the issue template, and `tools/qa/perf_run`.

## Template for new ADRs
```
## ADR-NNN — Title
- Status: Proposed|Accepted|Superseded by ADR-X   Date: YYYY-MM-DD
- Context / Decision / Rationale / Consequences / Sources
```
