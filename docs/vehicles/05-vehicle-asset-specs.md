# 05 — Vehicle asset specs (dimensions, budgets, rigs)

Engine-agnostic. Real dimensions are from `01` (tags carried). **All polygon, texture and bone budgets below are [TUNE] targets**, not sourced facts; they assume a modern PC/console open-world game with hundreds of visible vehicles, and must be re-set once the Chief Architect picks engine & platform targets. Triangle counts are for the *visible* mesh (tris, not verts).

## 1. Common conventions (need Chief Architect sign-off)
- Units: metres, scale 1:1. Origin: on ground plane, centred between wheels laterally, at the **front axle** longitudinally (alternatively centre of wheelbase — decide with Architect). Forward/up axes per engine.
- Pivot/Empty names (stable API for code): `root`, `body`, `wheel_FL/FR/RL/RR` (+ `wheel_F` for 3-wheelers/2-wheelers), `steer_pivot`, `susp_*` (optional), `seat_driver`, `seat_pax_N`, `exhaust`, `headlight_L/R`, `taillight_L/R`, `indicator_*`, `brake_L/R`, `horn_emitter`, `engine_emitter`, `door_*`, `damage_zone_*`.
- Collision: separate low-poly **compound box** collider per vehicle (≤ 8 boxes), plus convex hull for large vehicles; wheel casts use `wheel_*` transforms and radii in `VehicleDef`.
- Materials: PBR. Max 3 materials per LOD0 (body, glass/lights, interior/driver) for cars; 2 for NPC LODs. Shared texture atlas per class; livery variants by colour mask/decal channels.
- Driver and passengers are separate skinned meshes (seated pose + 2–3 idle variants); budget separate.
- Dirty/wear/damage: vertex-colour or mask texture channels; no unique textures per damage tier.

## 2. Per-vehicle spec

Real size from `01`. Mesh budgets: LOD0 (player/closeup), LOD1 (~30 m), LOD2 (~80 m), LOD3 (impostor/billboard or ≤ 300 tris).

| Vehicle | Real size (m) [tag] | LOD0 / LOD1 / LOD2 tris | Wheels (res) | Skinned bones | Notes |
|---|---|---|---|---|---|
| `cng_auto` (hero) | 2.658 × 1.300 × 1.700 [S2] | 30 000 / 12 000 / 3 500 | 3 × 1 500 | ≤ 30 (steer, suspension, driver arms, door flap/cage, hood flex, passenger seat) | Interior visible (driver cabin, meter, passenger bench, side cage/curtain); body side doors absent/optional as in RE; per-colour livery (Dhaka colours **TBD via photo reference**) |
| `cng_auto` (NPC) | same | 8 000 / 3 500 / 1 200 | 3 × 500 | 0 (rigid parts) | share hero textures at lower res |
| `cycle_rickshaw` | 2.4 × 1.1 × 1.74–1.83 [S5,S6] | 16 000 / 6 000 / 2 000 | 3 × 800 (spokes via alpha card at LOD1+) | ≤ 24 (rider legs/pedal crank sync, handlebar, hood open/closed, tassels via simple sway) | **Art-heavy**: painted back plate, hood, decorations, bell [S5]; art direction needs reference photo pack |
| `leguna` | [EST] ≈ 5.0 × 1.8 × 2.1 | 20 000 / 8 000 / 2 500 | 4 × 800 | ≤ 20 (door/rear step, hanging riders anim slots) | rider-hanging attachment sockets (rear step, side bars) [S30]; 11–14 seats [S28] |
| `bus_city` | 10.815 × 2.58 × 1.89 [S16] (body taller in practice; roof height TBD) | 45 000 / 18 000 / 6 000 | 6 × 1 000 | ≤ 24 (doors ×2, wipers, mirrors) | dents/scrapes heavily; destination boards; crowded interior low-poly passengers; 5.7 m WB [S16] |
| `bus_dd` | [EST] length ≈ 9.2 [S11] × 2.5 × 4.4 | 55 000 / 22 000 / 7 000 | 6 × 1 000 | ≤ 24 | interior upper deck visible (M3+) |
| `bus_artic` | [EST] ≈ 18 [S19] | 70 000 / 28 000 / 8 000 | 6 × 1 000 | ≤ 40 + articulation joint | defer to later milestone |
| `car_premio/allion` | 4.595 × 1.695 × 1.475 [S23] | 60 000 / 22 000 / 7 000 (hero-quality car), NPC LOD0 25 000 | 4 × 2 500 | ≤ 24 (steer, doors ×4, hood, trunk, wipers) | interior (dash, seats, steering wheel w/ steer anim) |
| `car_axio` | 4.400 × 1.695 × 1.475 [S25] | 55 000 / 20 000 / 6 000 | 4 × 2 500 | ≤ 24 | same rig as Premio (re-skin where sensible) |
| `moto_125` | 2.012 × 0.762 × 1.09 [S27] | 18 000 (bike) + rider 12 000 / 7 000 / 2 500 | 2 × 1 500 | bike ≤ 12; rider ≤ 45 (lean pose blend, pillion variant) | shared rider rig; pillion 0–2 variants |
| `truck_medium` | WB 4.86–5.33 [S34,S35]; body length TBD | 50 000 / 20 000 / 6 000 | 6 × 1 000 | ≤ 16 | cargo variants (covered van, open deck, tanker) with painted Bengali text decals |
| `pickup_light` | 5.350 × 1.860 × 1.810 [S36] | 35 000 / 14 000 / 4 500 | 4 × 1 500 | ≤ 20 | open deck, loadable props |
| `pickup_4x4` | 5.340 × 1.855 × 1.800 [S38] | 45 000 / 18 000 / 5 500 | 4 × 2 000 | ≤ 20 | |
| `ambulance_hiace` | 4.695 × 1.695 × 1.980 [S33] | 40 000 / 16 000 / 5 000 | 4 × 1 500 | ≤ 20 | siren bar + light emissive anim; rear doors open |

Budget rationale: scenes will usually show ≤ 30 T0/T1 vehicles near the camera at LOD0/1, 100+ at LOD2/3, so the aggregate scene triangle load stays ≈ 1–2 M for vehicles [EST arithmetic: 10×40k + 20×15k + 100×4k + rest]. Revisit when target frame budget known.

## 3. Textures
- Hero vehicles: 2K albedo/normal/ORM per vehicle (4K only for hero cars if memory allows); NPC variants: 1K/512 (mips). Shared trim sheets for rubber, glass, chrome.
- Livery system: colour mask + decals (stickers, text in Bengali and English) to build variants cheaply (e.g., CNG colours, bus liveries). **Colour/livery facts for Dhaka (CNG colour, bus company liveries) are TBD and must come from reference photos; not researched here.**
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
