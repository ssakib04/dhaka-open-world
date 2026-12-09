# 02 — Vehicle architecture (Godot 4.7.x, pending S-0)

Scope: physics model, per-class handling, damage, data schema, runtime structure. The runtime is **Godot 4.7.x** (exact patch pinned at spike S-0), Owner-approved pending S-0 [S56]. Not Unreal Engine 5: no Chaos Vehicles and no Mass. Near vehicles use Godot physics. Jolt is an option whose maturity in 4.7 is **[unverified]** [S56]. Far vehicles are kinematic lane-following. The earlier unprofiled pack proposals (≤ 8 full-physics vehicles, 2.0 ms) are withdrawn. Engine physics at 60 Hz is the Architect's later ruling in §1, Proposed until S-0. Design values are **[TUNE]** or **[EST]** unless tagged `[S#]`. Machine and frame budgets are the Architect's [S56], not measurements from this pack.

## 1. Goals
1. Arcade-realistic: believable weight transfer, load-dependent acceleration, roll risk for tall vehicles — but forgiving at the 5–60 km/h speeds that dominate Dhaka.
2. One model, many classes: all vehicles are data (`VehicleDef`) on top of the same solver. 3-wheelers, 2-wheelers and rickshaws are variants, not separate code paths where possible.
3. At most **4** vehicles on full Godot physics at once [S56]. The other simulated vehicles are kinematic lane-following (`04`).
4. Fixed timestep. **Architect ruling, to land in the next `feature/architecture` docs commit (SHA to follow):** engine physics 60 Hz, `max_physics_steps_per_frame` 4, set by Gameplay in `project.godot`. Engine-free AI and traffic decisions are fixed at 20 Hz, and poses are interpolated. Every lib that advances time takes `dt` explicitly. If 60 Hz vehicle physics blows the logic budget at S-0, the near vehicles stay at 60 Hz and the rest go kinematic at 20 Hz. This rate pair is Proposed; S-0 verifies it. Milestone 2 is offline single-player (`06` §A.10).

## 2. Layers

```
Input (player / AI controller) → ControlState {throttle, brake, steer, handbrake, horn, gearReq}
        ↓
Powertrain (engine curve, virtual gearbox, drive split)      → wheel drive torque
Brakes / steering (Ackermann or single-wheel steer)           → wheel brake torque, steer angle
Suspension (ray/shape cast + spring-damper + anti-roll)       → normal load per wheel
Tyre model (friction-ellipse, slip-based)                     → longitudinal & lateral force per wheel
Rigid body integrator (engine physics)                        ← forces at contact points + drag
Stability aids (arcade): yaw damping, anti-flip assist, low-speed steering assist
Damage + deformation                                          ← collision impulses
Presentation (wheel/steer/body-roll visuals, audio, VFX)
```

Player driving input and seated look are a player-only `DrivingInput` (throttle, brake, steer, handbrake, horn, gear, seated look), defined by Vehicles in `libs/dow_vehicle_api`. Gameplay calls `IVehicleEntry` only and does not write `DrivingInput`. The driving controller fills it after `HandOverInput(playerId, seatId)` returns (`03` §4, `06`). `SuspendInput(playerId)` zeros that input and holds the vehicle camera hooks. `ResumeInput(playerId)` restores them while the player is still seated. `ReleaseInput(playerId)` drops them. This module does not write the parked body's transform. On `HandOverInput`, Gameplay disables the player's `CharacterBody3D` (collision, physics, and processing off) and reparents the player's visual under the seat `Marker3D` this module exposes. On `ReleaseInput`, Gameplay reparents that visual back and places the player at `ExitGrant.worldPose`. **Proposed by Gameplay, agreed by Vehicles** [S58]. AI traffic does not use `IVehicleEntry` or `DrivingInput`. AI calls `IVehicle::set_control` with `VehicleControl` (throttle, brake, steer, handbrake, gear, and `bool horn`). `VehicleControl` has no look. **Architect ruling, to land in the next `feature/architecture` docs commit (SHA to follow).**

Physics integration for the ≤ 4 full-physics vehicles is Godot physics at the ruled 60 Hz. Jolt maturity in Godot 4.7 is **[unverified]** [S56]. Substep tyres ×2 when wheel slip > threshold remains a **[TUNE]** idea; it is not an Architect budget. The step count cap is `max_physics_steps_per_frame` 4, set by Gameplay.
Units: SI in these notes. Data and `libs/` use a local ENU frame in metres, float64, X=East, Y=North, Z=Up (ADR-007, Proposed) [S56]. The Godot adapter converts to Y-up, −Z-forward, single precision in one place (`DowCoord`). Traffic is **left-hand**. Catalogued vehicles that list RHD match that rule (Tata Yodha [S36]; the BRT plan's right-hand-drive buses [S19]). The manifest field is `drivingSide: "left"` [S57].

## 3. Rigid body & mass properties
- Per vehicle: total mass `m`, CoM position `(x_wb_frac, h_com)`, inertia tensor from box approximation `I = m/12·(w²+h², l²+h², l²+w²)` scaled by `inertiaScale` [TUNE] 0.8–1.2.
- **Payload model** (important for Dhaka): passengers/cargo add mass *and raise CoM*. `m_total = m_kerb + Σ occupants + cargo`; `h_com' = (m_kerb·h_kerb + Σ m_i·h_i)/m_total`. Legunas with riders on the outside and rickshaws with two adults have noticeably different handling to empty ones. This is the main "feel" differentiator [S29: low stability; S6: high CoG].
- Occupants: simple counters (0..N) with fixed seat heights; no per-passenger physics.

## 4. Wheels, suspension, tyres
**Wheel contact**: one ray (or short sphere) cast per wheel along suspension axis; `suspLength`, `suspTravel`, `springK`, `damperC`, `antiRollBar` [TUNE].

Per-wheel normal load `Fz = clamp(k·compression + c·compressionRate, 0, Fmax)`.

**Tyre force (simplified friction ellipse)**
```
slipAngle α = atan2(v_lat, |v_long| + ε)
slipRatio κ = (ωR − v_long) / max(|v_long|, v_min)
Fy_raw = −Cα · α                (linear region)
Fx_raw =  Cκ · κ
μ = μ0(surface) · loadSensitivity(Fz) · (1 − wear/wet factors)
(Fx, Fy) = limit_to_ellipse((Fx_raw, Fy_raw), μ·Fz)    // friction circle scaled by gripX/gripY
```
Use a smooth saturation (e.g. `F = μFz · tanh(F_raw / μFz)` then ellipse clamp) rather than full Pacejka: cheaper, forgiving, tunable. Pacejka-style curves can be swapped in later per class if the engine's wheel collider provides them.

**Surfaces** (`μ0`, rolling resistance): asphalt dry/wet, broken asphalt/potholes, brick/concrete, dirt/mud, waterlogged street (monsoon). Numeric values **[TUNE]** (e.g. dry asphalt 1.0, wet 0.65, mud 0.45, waterlogged street adds speed-dependent drag and engine-stall risk for low-intake vehicles). World Gen must provide surface type + roughness per road edge (see `06`).

**Low-speed assist**: below ≈5 km/h, blend tyre lateral force toward a kinematic bicycle model to avoid the jitter of slip-based tyres at zero speed.

## 5. Powertrain
- Engine curve as piecewise torque(rpm) from real peak data (e.g. CNG: 14.5 N·m @3500 rpm, 6.55 kW @5000 rpm [S1]); idle/redline [TUNE].
- **Virtual gearbox**: real gearbox data for the CNG unit was not found, so use automatic-feel virtual gears (3–5 ratios [EST]) tuned so that top speed and 0–40 km/h time match the targets in `03`. Manual-shift option can be added later.
- Drive layout per class: RWD (CNG: two driven rear wheels [S2: rear prop-shaft]), FWD (Premio/Allion/Axio [S23]), RWD trucks/buses, rider-powered (cycle rickshaw), single rear (motorcycle).
- Brakes: brake torque per axle with bias; ABS flag (Axio has ABS [S25 SRC-2]; most local vehicles don't → lock-up behaviour on rickshaws/CNG drum brakes [S2,S8]).
- Aero drag `F = ½ρ·CdA·v²` per class; rolling resistance `Crr·m·g` [S: formula; values EST].

## 6. Steering
- Ackermann for 4-wheelers, `maxSteer` [TUNE] tapering with speed: `δ_max(v) = δ0 / (1 + (v/v_ref)²)`.
- Min turning radius targets (for validation of the model): Premio/Allion 5.3 m [S23,S24]; HiAce 5.0 m [S33]; Yodha 12.5 m circle (dia) [S36]; others [EST] in the catalog.
- 3-wheeler (CNG): single front steered wheel; yaw dynamics emerge from tyre forces at the front contact and two rear contacts.
- 2-wheeler: see §8.

## 7. Per-class handling profiles (starting values — [TUNE]/[EST])

| Class | Grip feel | Steering | Body roll / flip risk | Braking | Notable |
|---|---|---|---|---|---|
| `cng_auto` | medium; narrow 4.00-8 tyres [S2] | quick, light, small radius | **High**: single front wheel; tipping lateral accel ≈0.49 g [EST]; warn/assist | weak drum [S2]; long stopping | very strong lateral filtering ability; sensitive to throttle lift in turns |
| `cycle_rickshaw` | low | slow, wide | **High** (CoG, hood wind) [S6] | very weak; ~10 km/h design [S8] | power from rider "stamina" resource; lateral nudging by other vehicles |
| `leguna` | medium-low (old tyres [EST]) | slow, loose | **Very high** when loaded/outside riders [S29,S30] | mediocre | overload stalls/stops; aggressive AI |
| `bus_city` | medium | heavy, big swept path, assist | medium; high vertical CoG with standing load [EST] | air brakes [S16] but long distance | rear overhang swing; huge momentum |
| `bus_dd` | medium | heavy | **High** top-heavy (≈4.4 m tall [EST]) | air drum [S11] | overhead clearance matters |
| `bus_artic` | medium | articulation joint, trailer swing | medium | air | needs 2-body joint; **defer to later milestone** |
| `car_premio` / `car_axio` | high | precise, FWD understeer at limit | low | disc front/drum rear [S23] | reference "normal car" |
| `moto_125` | medium | lean-based | falls over (low-side) if over-braked/low grip | strong relative to mass | filters through gaps |
| `truck_medium` | medium | heavy | medium-high when loaded | air brakes | slow acceleration |
| `pickup_*` | medium | medium | medium | disc/drum [S33-like] | load bed effects |
| `ambulance` | medium-high | quick | low-medium | disc/drum [S33] | siren behaviour |

## 8. Two-wheelers (motorcycle, bicycle-like)
Arcade approach to avoid full inverted-pendulum physics: treat the rider+bike as a kinematic-lean body: target lean angle `φ = atan(v²·κ/g)` (κ = path curvature), clamp `|φ| ≤ φmax` (≈45° [TUNE]); lean drives visual roll and lateral tyre force. Fall-over triggers: excessive lean error, low μ with hard braking, collision. Motorcycle uses the same powertrain/tyre code with two wheels and no roll constraint.

## 9. Stability aids (arcade layer, all per-class and switchable)
- **Anti-flip assist**: when roll rate/angle exceeds threshold, apply counter-torque proportional to excess; strength per class (`cng_auto` and `leguna` weaker so tipping remains possible but gradual; [TUNE]).
- **Yaw damping**: small torque against yaw rate at high slip.
- **Steer-into-skid assist**: optional for gamepad.
- **Collision stability**: clamp post-collision angular velocity to avoid physics explosions.

## 10. Damage model
Goals: readable, cheap, class-appropriate, non-grisly. NPC vehicles in LOD>0 don't run damage (they use scripted "bump" outcomes).

1. **Zones**: front, rear, left, right, roof, wheels (per wheel), glass/lights. Each zone has `hp` and `armor` (Metal body: cars/buses; thin: rickshaw hood/CNG body; frame-only: cycle rickshaw).
2. **Impact → damage**: from collision impulse `J` and relative normal speed `v_n`: `dmg = max(0, 0.5·μ_eff·v_n² − threshold)·zoneFactor`, with `μ_eff` the reduced mass of the pair so heavy-vs-light is asymmetric (a bus damages a CNG much more than vice versa). Threshold avoids damage from touching.
3. **Visual tiers**: tier 0 clean → tier 1 scuffs/decals → tier 2 dents (blend-shape or vertex-displacement mask) → tier 3 broken parts (mirrors, headlamps, door/hood hanging, cage/hood torn on CNG/rickshaw, windscreen cracks).
4. **Functional effects** (class-specific): steering pull (bent wheel/tie rod), drag/engine-power loss at hp<50 %, tyre burst, wheel detach on rickshaws/CNG, engine stall, CNG leak/fire only as a rare scripted event (opt-in, rating decision for GTA-1).
5. **Passengers/riders**: simple health pool; ejection only for 2-wheelers and leguna riders hanging outside; no ragdoll requirement at M2.
6. **Repair**: garage/roadside mechanic restore; `hp` regen none.
7. Collision shapes: compound boxes per class; **not** per-vertex. Wheels use shape casts only.

## 11. Data schema (`VehicleDef`, JSON/YAML, engine-agnostic)
```jsonc
{
  "id": "cng_auto",
  "mass": { "kerb": 398, "driver": 70, "paxMax": 3, "paxMass": 60, "cargoMax": 100 },   // kerb [S2]; others [EST]
  "dims_m": { "length": 2.658, "width": 1.300, "height": 1.700, "wheelbase": 2.000 },    // [S2]
  "com": { "xFrac": 0.55, "h": 0.60 },                                                   // [EST]
  "wheels": [ { "pos": [0.0, 0.2, 0.0], "steer": true, "drive": false, "radius": 0.20, "width": 0.10 }, ... ],
  "susp": { "travel": 0.10, "k": 18000, "c": 1500, "arb": 0 },                           // [TUNE]
  "tyre": { "mu0": 1.0, "Calpha": 6.0, "Ckappa": 10.0, "loadSens": 0.1 },                // [TUNE]
  "engine": { "torqueCurve": [[1000,8],[3500,14.5],[5000,12.5],[6000,9]], "idle": 1200, "redline": 5800 }, // peak [S1]
  "gearbox": { "type": "virtualAuto", "ratios": [ ... ], "final": 0.0 },                 // [EST]
  "brakes": { "maxTorque": [..], "bias": 0.4, "abs": false },
  "aero": { "CdA": 1.1, "rollRes": 0.02 },                                               // [EST]
  "limits": { "vmaxKph": 63, "gradeability": 0.15 },                                     // [S2,S3]
  "stability": { "antiFlip": 0.5, "yawDamp": 0.3 },
  "damage": { "zones": [...], "profile": "light_metal" },
  "audio": "cng_4stroke_single",                                                    // RE 4S is a four-stroke single [S1,S2]
  "ai": { "persona": "weaver", "widthMargin": 0.15, "aggression": 0.7 }
}
```

## 12. Runtime structure
Layering uses the Architect's terms [S56]. Engine-free logic comes first and is tested against the road-graph JSON and fixtures, with no Godot headers in `libs/`.

| Layer | Path | What it is |
|---|---|---|
| Engine-free API | `libs/dow_vehicle_api/` | C++20 header `include/dow/vehicle.h`. No engine headers, no `godot-cpp`. |
| Engine-free traffic | `libs/dow_traffic_logic/` | Lane-graph logic. Same rule: no engine headers. |
| GDExtension | `extensions/vehicle/`, `extensions/traffic/` | C++ adapters. Binaries are built, not committed. |
| Godot modules | `game/modules/vehicle/`, `game/modules/traffic/` | GDScript and scenes. |
| Assets | `game/assets/vehicles/` | Small binaries only. |
| Notes | `docs/vehicles/` | This pack. |

No platform-specific APIs outside `libs/dow_core/platform/` (Architect-owned). Public API for Architect review: `IVehicle`, `IVehicleFactory`, `ITrafficQuery`. Vehicle must not read tiles directly; Traffic must not place roads [S56].

- `VehicleDef` stays data. The Godot physics body exists only for `VehicleLod::FullPhysics`.
- Two contracts, both implemented by Vehicles. `IVehicleEntry` (`RequestEnter`, `RequestExit`, `HandOverInput`, `SuspendInput`, `ResumeInput`, `ReleaseInput`) is the player-to-vehicle contract [S58]. `IVehicle` is the AI/traffic-to-vehicle contract: `set_control`, `state`, `set_lod`. `request_enter` and `exit` are not on `IVehicle`. `DrivingInput` is player-only and holds seated look plus driving input. `VehicleControl` gains `bool horn` for AI honking and still has no look. **Architect ruling, to land in the next `feature/architecture` docs commit (SHA to follow).**
- `DowVehicle` is the production Godot node. `DowSandboxVehicle` is the Milestone 2 placeholder scene under `game/modules/vehicle/`. It instances `DowVehicle` with a placeholder mesh and driving controller. M2-7 depends on that scene. Gameplay calls `IVehicleEntry` only and does not build either. Vehicles exposes a seat `Marker3D`. Gameplay reparents the player's visual under it and disables the `CharacterBody3D` while seated. Vehicles does not write that body's transform. Vehicles chooses the exit pose and returns it as `ExitGrant.worldPose`. Gameplay places the player there. **Proposed by Gameplay, agreed by Vehicles** [S58]. The marker name `seat_driver` versus `Seat_Driver` is still open.
- LOD is the Architect's `VehicleLod`: `Kinematic`, `Simplified`, `FullPhysics` [S56]. At most 4 vehicles are `FullPhysics`. Far vehicles are `Kinematic` lane-following. Traffic drives a vehicle only through `set_control`, or by a kinematic pose update, never by writing physics internals.
- Frame target [S56]: 30 fps, 1280×720 internal, upscaled, on a fanless MacBook Air M2 with 8 GB unified RAM. Traffic logic budget is ≤ 1.0 ms for 60 simulated vehicles (`04`). The earlier ≤ 8 full-physics and 2.0 ms figures are withdrawn. None of this has been measured; S-0 has not been run.

## 13. Validation plan (once playable)
- Top speed and 0–40 km/h targets vs data (CNG: 63–65 km/h [S2,S3], 0–40 ≈ 9 s [EST]).
- Min turning radius vs sourced figures (Premio 5.3 m [S23], HiAce 5.0 m [S33], Yodha 12.5 m dia [S36]).
- Tip-over threshold for CNG ≈0.45–0.5 g [EST].
- Report discrepancies instead of tuning silently.

## 14. Language and test runner

ADR-002 and `docs/architecture/coding-standards.md` (feature/architecture `57b2845`) fix the `libs/` language: **C++20**, no engine headers, CMake, unit tests on the free runners. Those docs name Catch2 or GoogleTest and do not pin a version or a download. This pack uses a small assert harness in each test executable and CTest, so the tests build with nothing beyond the system compiler. Command:

`cmake -S libs -B build/libs -DCMAKE_CXX_COMPILER=g++ && cmake --build build/libs && ctest --test-dir build/libs --output-on-failure`

Godot scenes under `game/` are GDScript. Headless checks use the official Godot 4.7.2 editor binary (`--headless`). S-0 has not pinned the patch; 4.7.2 is the latest 4.7 stable used to run the tests, not a project pin. No `project.godot` existed on `develop` or `feature/architecture`, so `game/project.godot` was added at the Architect's path rather than a second project root. Gameplay still owns that file.
