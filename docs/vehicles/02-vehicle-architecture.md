# 02 — Vehicle architecture (engine-agnostic)

Scope: physics model, per-class handling, damage, data schema, runtime structure. Written so it can be implemented in any engine with rigid bodies + ray/shape casts (Unity, Unreal/Chaos, Godot, custom). Engine choice is pending from the Chief Architect ([ADR-0002](../../TECHNICAL_DECISIONS.md): no engine is selected). The Architect has proposed Godot 4 rather than Unreal for the Mac dev machine; that proposal is pending the owner's approval and is not an ADR. These notes stay engine-neutral and do not use Unreal types in the entry interface. Budget figures below are **[TUNE] proposals** for the dev machine, a MacBook Air M2 (entry-level Apple Silicon laptop GPU, unified memory, no dedicated VRAM). They are not measurements. Design values are **[TUNE]** or **[EST]** unless tagged `[S#]`.

## 1. Goals
1. Arcade-realistic: believable weight transfer, load-dependent acceleration, roll risk for tall vehicles — but forgiving at the 5–60 km/h speeds that dominate Dhaka.
2. One model, many classes: all vehicles are data (`VehicleDef`) on top of the same solver. 3-wheelers, 2-wheelers and rickshaws are variants, not separate code paths where possible.
3. Cheap enough for the dev laptop: proposal **≤ 8** simultaneous full-physics vehicles **[TUNE]**; everything else uses the kinematic traffic LOD from `04`.
4. Deterministic enough for replays/net later: fixed timestep, no frame-dependent randomness.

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

Player driving input, including seated look, enters this stack only after `HandOverInput(playerId, seatId)` returns (`03` §4, `06`). `SuspendInput(playerId)` zeros that input and holds the vehicle camera hooks. `ResumeInput(playerId)` restores them while the player is still seated. `ReleaseInput(playerId)` drops them. From `HandOverInput` until `ReleaseInput`, this module writes the parked on-foot pawn's transform. AI traffic does not use `IVehicleEntry`.

Fixed physics step: **60 Hz** (16.67 ms) **[TUNE] proposal** for the MacBook Air M2. If a profile on that machine misses the frame, the fallback proposal is **30 Hz** before raising the full-physics count. Substep tyres ×2 when wheel slip > threshold. Neither rate has been measured.
Units: SI. World up-axis and coordinate handedness still follow the Chief Architect. Traffic is **left-hand** (project decision: Bangladesh drives on the left). Catalogued vehicles that list RHD match that rule (Tata Yodha [S36]; the BRT plan's right-hand-drive buses [S19]).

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

## 12. Runtime structure (proposal)
- `VehicleDef` assets (data) → `VehicleInstance` (state) → `VehicleSolver` (system, runs fixed-step) → `VehicleView` (visuals).
- Controllers: `ControlState` (throttle, brake, steer, handbrake, horn, gear request) is filled by this module's driving controller only after `HandOverInput(playerId, seatId)` returns. Seated look is part of that handed-over input and feeds the vehicle camera hooks, not a Gameplay camera profile. `RequestEnter` only reserves the seat. Until `HandOverInput` returns, Gameplay owns on-foot control, interaction, and entry/exit (`IInteractable` / `IVehicleEntry`), and this module must not simulate driving input. `DowSandboxVehicle` is the Milestone 2 actor that implements those methods (`06`). AI traffic uses `AIController` (from `04`); cutscenes use `ScriptedController`. `SuspendInput` / `ResumeInput` / `ReleaseInput` are how Gameplay changes that ownership after the handover. Between `HandOverInput` and `ReleaseInput`, this module writes the parked on-foot pawn's transform, and `ReleaseInput` writes the exit pose once.
- LOD of simulation: **FullPhysics** (proposal ≤ 8 near the player, **[TUNE]**), **Kinematic** (follow path + simple collision), **Statistical** (no entity). Handoff rules in `04 §8`. Both Full & Kinematic share the same `VehicleDef` so swaps preserve size/mass/class.
- Performance proposal (**[TUNE]**, unprofiled, dev laptop): all full-physics vehicles together stay within **2.0 ms** CPU/frame. The earlier mid-range-PC sketch (0.08 ms × 30 vehicles) is not the target.

## 13. Validation plan (once playable)
- Top speed and 0–40 km/h targets vs data (CNG: 63–65 km/h [S2,S3], 0–40 ≈ 9 s [EST]).
- Min turning radius vs sourced figures (Premio 5.3 m [S23], HiAce 5.0 m [S33], Yodha 12.5 m dia [S36]).
- Tip-over threshold for CNG ≈0.45–0.5 g [EST].
- Report discrepancies instead of tuning silently.
