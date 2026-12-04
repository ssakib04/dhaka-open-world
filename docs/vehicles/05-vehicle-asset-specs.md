# 05 — Vehicle asset specs (dimensions, budgets, rigs)

Real dimensions are from `01` (tags carried) and are unchanged. The runtime is Godot 4.7.x pending S-0 [S56]. **Polygon, texture, and bone rows below stay [TUNE] proposals.** They were not re-measured. They have to fit the Architect's caps: ≤ 2 million visible triangles, impostors beyond 120 m, game process ≤ 3 GB, 30 fps at 1280×720 internal, on a MacBook Air M2 with 8 GB unified RAM [S56]. Free tools and free-licence assets only [S56, ADR-009]. Triangle counts are for the visible mesh (tris, not verts). At most 12 simulated vehicles have a full mesh, and at most 4 of those are full physics (`04`).

## 1. Common conventions (need Chief Architect sign-off)
- Units: metres, scale 1:1. Asset origin: on the ground plane, centred between the wheels laterally, at the front axle longitudinally (centre of the wheelbase is still an open art choice). World axes in data and `libs/` are ENU, X=East, Y=North, Z=Up, float64. The Godot adapter converts to Y-up, −Z-forward in `DowCoord` [S56]. Do not store a second axis convention in the mesh.
- Pivot/Empty names (stable API for code): `root`, `body`, `wheel_FL/FR/RL/RR` (+ `wheel_F` for 3-wheelers/2-wheelers), `steer_pivot`, `susp_*` (optional), a seat `Marker3D`, `seat_pax_N`, `exhaust`, `headlight_L/R`, `taillight_L/R`, `indicator_*`, `brake_L/R`, `horn_emitter`, `engine_emitter`, `door_*`, `damage_zone_*`. Whether the driver marker is named `seat_driver` or `Seat_Driver` is still open. **Proposed by Gameplay, agreed by Vehicles:** Gameplay reparents the player's visual under that marker while seated. Vehicles does not write the parked body's transform (`06`).
- Collision: separate low-poly **compound box** collider per vehicle (≤ 8 boxes), plus convex hull for large vehicles; wheel casts use `wheel_*` transforms and radii in `VehicleDef`.
- Materials: PBR. Max 3 materials per LOD0 (body, glass/lights, interior/driver) for cars; 2 for NPC LODs. Shared texture atlas per class; livery variants by colour mask/decal channels.
- Driver and passengers are separate skinned meshes (seated pose + 2–3 idle variants); budget separate.
- Dirty/wear/damage: vertex-colour or mask texture channels; no unique textures per damage tier.

## 2. Per-vehicle spec

Real size from `01` (unchanged). Mesh budgets are **[TUNE] proposals**: LOD0 (player/closeup), LOD1 (~15 m), LOD2 (~40 m), LOD3 (impostor/billboard or ≤ 200 tris).

| Vehicle | Real size (m) [tag] | LOD0 / LOD1 / LOD2 tris [TUNE] | Wheels (res) [TUNE] | Skinned bones | Notes |
|---|---|---|---|---|---|
| `cng_auto` (hero) | 2.658 × 1.300 × 1.700 [S2] | 8 000 / 3 000 / 1 000 | 3 × 400 | ≤ 30 (steer, suspension, driver arms, door flap/cage, hood flex, passenger seat) | Interior visible (driver cabin, meter, passenger bench, side cage/curtain); body side doors absent/optional as in RE; per-colour livery (Dhaka colours **TBD via photo reference**) |
| `cng_auto` (NPC) | same | 2 500 / 1 000 / 400 | 3 × 150 | 0 (rigid parts) | share hero textures at lower res |
| `cycle_rickshaw` | 2.4 × 1.1 × 1.74–1.83 [S5,S6] | 5 000 / 2 000 / 700 | 3 × 250 (spokes via alpha card at LOD1+) | ≤ 24 (rider legs/pedal crank sync, handlebar, hood open/closed, tassels via simple sway) | **Art-heavy**: painted back plate, hood, decorations, bell [S5]; art direction needs reference photo pack |
| `leguna` | [EST] ≈ 5.0 × 1.8 × 2.1 | 6 000 / 2 500 / 800 | 4 × 250 | ≤ 20 (door/rear step, hanging riders anim slots) | rider-hanging attachment sockets (rear step, side bars) [S30]; 11–14 seats [S28] |
| `bus_city` | 10.815 × 2.58 × 1.89 [S16] (body taller in practice; roof height TBD) | 12 000 / 5 000 / 1 500 | 6 × 300 | ≤ 24 (doors ×2, wipers, mirrors) | dents/scrapes heavily; destination boards; crowded interior low-poly passengers; 5.7 m WB [S16] |
| `bus_dd` | [EST] length ≈ 9.2 [S11] × 2.5 × 4.4 | 14 000 / 5 500 / 1 800 | 6 × 300 | ≤ 24 | interior upper deck visible (M3+) |
| `bus_artic` | [EST] ≈ 18 [S19] | 16 000 / 6 000 / 2 000 | 6 × 300 | ≤ 40 + articulation joint | defer to later milestone |
| `car_premio/allion` | 4.595 × 1.695 × 1.475 [S23] | 8 000 / 3 000 / 1 000 | 4 × 600 | ≤ 24 (steer, doors ×4, hood, trunk, wipers) | NPC car (Milestone 3). Interior (dash, seats, steering wheel w/ steer anim). Brand name plus a generic or stylized mark |
| `car_axio` | 4.400 × 1.695 × 1.475 [S25] | 7 000 / 2 500 / 800 | 4 × 600 | ≤ 24 | same rig as Premio (re-skin where sensible) |
| `moto_125` | 2.012 × 0.762 × 1.09 [S27] | 6 000 (bike) + 4 000 rider / 2 500 / 800 | 2 × 400 | bike ≤ 12; rider ≤ 45 (lean pose blend, pillion variant) | shared rider rig; pillion 0–2 variants |
| `truck_medium` | WB 4.86–5.33 [S34,S35]; body length TBD | 12 000 / 5 000 / 1 500 | 6 × 300 | ≤ 16 | cargo variants (covered van, open deck, tanker) with painted Bengali text decals |
| `pickup_light` | 5.350 × 1.860 × 1.810 [S36] | 8 000 / 3 000 / 1 000 | 4 × 400 | ≤ 20 | open deck, loadable props |
| `pickup_4x4` | 5.340 × 1.855 × 1.800 [S38] | 10 000 / 4 000 / 1 200 | 4 × 500 | ≤ 20 | |
| `ambulance_hiace` | 4.695 × 1.695 × 1.980 [S33] | 9 000 / 3 500 / 1 100 | 4 × 400 | ≤ 20 | siren bar + light emissive anim; rear doors open |

Budget rationale (**[TUNE] proposal**, not a GPU measurement): one hero at LOD0 and the other nearby vehicles at LOD1 or lower, with distant traffic on impostors, aiming to keep vehicle triangles in view under about 150 000. Unified memory on the dev laptop is shared with the CPU, so this cap is deliberately small. Profile on the MacBook Air M2 before raising it.

## 3. Textures
- **[TUNE] proposal** for unified memory with no dedicated VRAM: hero CNG albedo/normal/ORM at 1024. NPC classes share a 512 atlas. No 2K or 4K vehicle maps in this proposal. Shared trim sheets for rubber, glass, and chrome stay small and reused.
- Livery system: colour mask + decals (stickers, text in Bengali and English) to build variants cheaply (e.g., CNG colours, bus liveries). Real brand names are allowed. Marks on the mesh are the name plus a generic or stylized shape. Real manufacturer logos remain an open owner decision. **Colour/livery facts for Dhaka (CNG colour, bus company liveries) are TBD and must come from reference photos; not researched here.**
- Windows: transparent with interior card, no fully modelled interior at LOD2+.

## 4. Rig & animation requirements
- **Wheels**: spin (from physics), steer (front wheels), suspension compression offsets — driven by code, not baked.
- **Body**: roll/pitch from physics; extra "wobble" bone for rickshaw hood, tassels, CNG cage canvas.
- **Rickshaw cycle**: pedalling animation driven by speed/torque state; crank, chain visual, leg IK (2-bone) or blended clips (idle, pedal slow/fast, stand-and-pedal, coast, push).
- **Motorcycle**: lean blend ±45° [TUNE], steering, rider shifting weight; low-side fall animation.
- **Doors/openings**: bus doors (open/close), HiAce rear doors, car doors for entering (M3+); CNG: driver sits in open cab with no doors, passenger side partly open (verify with photo reference).
- **Passenger rigs**: seated poses; hanging-on poses for leguna/bus (M3+).
- **Damage**: blend shapes/vertex-displacement masks for dents (tier 2), detachable parts (mirrors, bumpers, doors, hood) as separate meshes with sockets; glass crack decal sets.
- **FX sockets**: exhaust (puff/smoke), horn, dust per wheel, water splash.
- **Audio**: engine loops per class (CNG single-cylinder 4-stroke [S1]; diesel bus/truck; petrol Premio/Axio; motorbike 125 cc), horn sets (Dhaka horn culture; per-class), siren; need an engine-layered RPM system.

## 5. Naming and pipeline
- Export: glTF 2.0 / FBX per engine decision (open question). Naming: `veh_<id>_lod<N>.<ext>`; textures `veh_<id>_<channel>.png`.
- Provide `VehicleDef` JSON/YAML next to each asset (`02 §11`).
- QA checklist: scale test against dimensions in `01`; pivot test; wheel-radius test vs `VehicleDef`; collider test; LOD popping test; polycount report; license/ownership note per asset (AI-generated/third-party/own — GTA-1 to decide pipeline).

## 6. Production priority (suggested)
Milestone 2 needs the one drivable vehicle: the `cng_auto` hero. NPC traffic meshes wait for Milestone 3 ([`PROJECT_ROADMAP.md`](../../PROJECT_ROADMAP.md)).

M3 traffic meshes, suggested order: `cng_auto` (NPC), `car_premio` (NPC), `cycle_rickshaw` (NPC), `bus_city` (NPC, low), then `leguna`, `moto_125`, `truck_medium`, `pickup_light`, `ambulance_hiace`, rickshaw hero. M4+: `bus_dd`, `bus_artic`, `car_axio`, `pickup_4x4`, further variants.
