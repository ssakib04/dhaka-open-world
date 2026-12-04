# 03 — Driving mechanics spec: first drivable vehicle (Milestone 2)

## 1. Choice and justification
**Recommended first drivable vehicle: the CNG auto-rickshaw (`cng_auto`, Bajaj RE 4S CNG class).**
Fallback if the CNG does not feel right: Toyota Premio/Allion 1.5 (`car_premio`). It reuses the same solver with 4 wheels. [`PROJECT_ROADMAP.md`](../../PROJECT_ROADMAP.md) asks for one drivable vehicle in Milestone 2, so the Premio is a replacement candidate, not a second Milestone 2 vehicle.

Why the CNG:
1. **Identity**: CNG auto-rickshaws are core to Dhaka street life (6.1 % of trips in 2023 [S43]; typical "light passenger" vehicle driven by the weaving/racing drivers surveyed in [S49]). A player's first drive sets the tone of the game.
2. **Best-documented numbers**: official manufacturer specs for dimensions, mass, power, torque, tyres, brakes, gradeability, top speed [S1,S2,S3], so the first vehicle is grounded in real data. (Premio is also well documented [S23], Axio only via a secondary site [S25].)
3. **Forgiving speed range**: 63–65 km/h top speed [S2,S3]; the whole gameplay envelope is ≤ 65 km/h, which loosens streaming and physics demands for Milestone 2 (road streaming speed is bounded). Traffic AI is Milestone 3.
4. **Small footprint (1.3 m wide [S2])**: exercises the interesting Dhaka problem — filtering through dense, lane-less traffic — and the tight road profiles World Gen must provide.
5. **Reusable**: the same code later drives motorcycles, legunas (heavier RWD) and rickshaw-vans.

Risks: three-wheel handling is harder to make feel good than a four-wheeler (tipping, single steered front wheel); mitigation = arcade stability layer (§6) and the Premio fallback. If the Chief Architect's engine has no convenient arbitrary-contact-point wheel API, build wheels as manual ray casts (§ in `02`).

## 2. Vehicle data (see `01` for sources)
| Item | Value | Tag |
|---|---|---|
| Dimensions | 2.658 × 1.300 × 1.700 m; WB 2.000 m; GC 0.20 m | [S2] |
| Kerb mass | 398 kg (alt. 362 kg [S4 SRC-2]) | [S2] |
| Laden (driver + 2 pax) | ≈ 588 kg; max pax 3 (4 incl. driver per [S4]) | [EST] |
| Engine | 198.88 cc 4-stroke; 6.55 kW @ 5000 rpm; 14.5 N·m @ 3500 rpm | [S1] |
| Tyres | 4.00-8 front and rear | [S2] |
| Brakes | hydraulic drum, all wheels | [S2] |
| Top speed | 63–65 km/h | [S2,S3] |
| Gradeability | 15 % (8.53°) | [S2] |
| Fuel | CNG 4–4.5 kg (30 L water-capacity at 220 bar) + 8 L petrol | [S1,S2] |
| Wheel radius | ≈0.20 m (4.00-8 ⇒ ≈ 8″ rim + ≈4″ section each side) | [EST] |
| CoM | ≈0.60 m high, ≈55 % of wheelbase rearward of the front axle, empty ≈0.50 m | [EST] |
| Half track (rear) | ≈0.55 m | [EST] |

## 3. Performance targets (what "feels right" means)
My own point-mass estimate, constant-power with a traction cap of 0.45·m·g, CdA 1.1 m², Crr 0.02, 85 % driveline efficiency (all **[EST]**):

| Condition | 0–30 km/h | 0–40 km/h | 0–50 km/h | Reaches 60 km/h |
|---|---|---|---|---|
| Empty + driver (468 kg) | 3.6 s | 6.8 s | – | – |
| Driver + 2 pax (588 kg) | 4.6 s | 8.7 s | 16 s | ≈36 s (asymptotic) |
| Driver + 3 pax (648 kg) | 5.0 s | 9.8 s | – | – |

Notes: this ignores clutch/gear/torque-at-low-rpm limitations, so a real RE is probably *slower* off the line than this; in-game targets are therefore **[TUNE]**: 0–40 km/h = 8–10 s laden (6–7 s empty), top speed capped at 63 km/h (reached only on long straights), ~13–15 % hill start with a full load is possible but slow. Steady 63 km/h needs ≈5.6 kW at the wheels in my estimate, matching the 6.55 kW crank rating × 0.85 [EST].

Braking: drum brakes [S2]; target deceleration **[TUNE]** ≈ 4.5 m/s² dry (0.46 g), 3.0 m/s² wet; stopping from 40 km/h ≈ 14 m dry (v²/2a = 61.7/9). Lock-up allowed (no ABS).

Turning: min radius **[EST]** ≈3.0–3.5 m (curb-to-curb ≈ 3.5–4 m) — to be checked against Bajaj's official figure if found (not in the sourced pages). Steering max angle at the front wheel ≈ 40° [TUNE]; speed-sensitive taper `δ_max = 40°/(1+(v/6 m/s)²)`.

## 4. Controls
These rows are the player-only `DrivingInput` on `DowSandboxVehicle`. That scene instances the production node `DowVehicle` with a placeholder mesh and driving controller (`06`). The rows apply only after `HandOverInput(playerId, seatId)` returns. `RequestEnter(playerId, Seat.Driver)` reserves the seat and does not start them. `SuspendInput(playerId)` zeros them and holds the vehicle camera hooks. `ResumeInput(playerId)` restores them if the player is still seated. `ReleaseInput(playerId)` stops them. Vehicles does not own the driving controller before `HandOverInput` returns. The player CNG is one of at most four `FullPhysics` vehicles and uses Godot physics at 60 Hz (Proposed; S-0 verifies). Jolt maturity in 4.7 is **[unverified]** [S56]. AI honking is `VehicleControl.horn`, not this table. `VehicleControl` has no look. **Architect ruling, to land in the next `feature/architecture` docs commit (SHA to follow).**

Seated look is part of `DrivingInput`. Gameplay still reads `exit_vehicle` and `pause` [S58]. Those are not driving controls and are not in this table. Gameplay calls `IVehicleEntry` only and does not write `DrivingInput`. Vehicles does not write the parked body's transform. On `HandOverInput`, Gameplay disables the player's `CharacterBody3D` (collision, physics, and processing off) and reparents the player's visual under the seat `Marker3D`. On `ReleaseInput`, Gameplay reparents that visual back and places the player at `ExitGrant.worldPose`. Vehicles chooses that pose: driver-side door first, clearance-checked, then the other sides. **Proposed by Gameplay, agreed by Vehicles.** The marker name `seat_driver` versus `Seat_Driver` is still open. Signatures are in `06`.

| Input | Keyboard/gamepad | Behaviour |
|---|---|---|
| Throttle | W / RT | drives torque request (0..1) through engine curve and virtual gears |
| Brake / reverse | S / LT | brake if moving forward; reverse after 0.3 s standstill |
| Steer | A D / left stick | analog; keyboard smoothed (rate 3.0/s up, 5.0/s down [TUNE]) |
| Seated look | binding not set in this note | handed-over camera look while seated; aims the vehicle camera hooks (§8) |
| Handbrake | Space / B | locks rear brakes → rear slide, quick turns |
| Horn | H / R3 | player `DrivingInput` after `HandOverInput` (**[TUNE]** binding). AI honk is `VehicleControl.horn`. Nearby AI yields or shifts (§7 and `04`) |
| Lights/indicators | optional | cosmetic M2 |
| Passenger pick-up/drop | contextual | M3+ feature; hooks only in M2 |

## 5. Drive state machine
`Off → Idle → Driving ↔ Braking ↔ Reversing`; `Stalled` (engine) when waterlogged depth > intake height [EST: 0.4 m] or on collision damage; `Tipped` (rolled over ≥ 60° for > 1 s → recover by respawn/flip prompt).
Virtual gears: 4 forward [EST], auto up-shift at ≈4800 rpm, down-shift at ≈2200 rpm, gear change interrupts torque for 150 ms [TUNE] to give an authentic "lurch".

## 6. Handling model specifics
- **Layout**: front steered wheel (centre), two driven rear wheels. Differential: open (simplified: equal torque split) [EST, not sourced].
- **Normal loads**: static ≈ 45 % front / 55 % rear laden **[EST]** (CoM at 55 % of wheelbase behind the front axle); braking shifts to front; lateral transfer to outer rear wheel.
- **Tip-over**: tipping line front-wheel → outer rear wheel; with my geometry the steady lateral acceleration to tip is ≈0.49 g (CoM 0.6 m, half-track 0.55 m, WB 2.0 m, CoM at 55 % rearward — geometry **[EST]**). Gameplay handling:
  - Warning band: 0.30–0.45 g → inner rear wheel lifts, body-roll animation, creak/passenger-yelp audio.
  - Anti-flip assist: soft counter-torque starting at 0.40 g; intensity 0.5 (so deliberate tipping is possible at ≥ 0.55 g, e.g. high-speed swerve or curb hit) [TUNE].
  - Laden with 3 pax and cargo on top: CoM +0.1 m → tipping lateral accel drops ≈15 % [EST].
- **Understeer/oversteer**: single front wheel tends to plough (understeer) if overloaded; throttle lift shifts weight forward; handbrake induces rear slide. [TUNE].
- **Road effects**: potholes and broken asphalt cause vertical impulses and wobble (surface `roughness` from World Gen); waterlogged roads add drag and stalling.
- **Kerb/obstacle interaction**: small wheels (≈0.4 m diameter [EST]) make curbs > 0.15 m hard blockers.

## 7. Dhaka-specific mechanics
[`PROJECT_ROADMAP.md`](../../PROJECT_ROADMAP.md) puts traffic in Milestone 3 and police response in Milestone 4. Milestone 2 is the player CNG on real roads. The behaviours below are the driving-side contract for that later traffic. They are hooks, not a Milestone 2 traffic system.
1. **Horn-nudge**: pressing horn applies a small lateral "yield" request to AI agents ahead within 20 m whose persona allows it (`04 §5.4`).
2. **Squeeze**: collision margin between our small vehicle and AI vehicles is intentionally tight (0.15 m body-to-body [TUNE]); AI personas leave gaps rather than hard-braking.
3. **Rickshaw/NMV sensitivity**: collisions with slow NMVs cause speed loss and AI reactions (honk, swear audio later), not vehicle destruction.
4. **Police/hand signals**: stopping rule at police-controlled junctions is a soft rule: fines/heat system TBD with GTA-1.
5. **Fuel/CNG** (optional M3): fuel range from tank data [S1,S2]; refuelling at stations.

## 8. Camera/feel (vehicle camera hooks)
Gameplay owns the InputMap, on-foot control, and the on-foot camera until `HandOverInput(playerId, seatId)` returns. After that call, until `ReleaseInput`, Vehicles owns the driving controller and the vehicle camera hooks. The vehicle `Camera3D` is current and Gameplay's follow camera is inactive. Seated look is `DrivingInput`. `EnterGrant` carries no camera profile for Gameplay to apply. `SuspendInput` holds these hooks. `ReleaseInput` turns them off. Gameplay still reads `exit_vehicle` and `pause`. **Architect ruling, to land in the next `feature/architecture` docs commit (SHA to follow):** ARCHITECTURE.md §5 gets this seated exception. Feel targets are **[TUNE]** proposals: chase camera, FOV 70→85° scaling with speed, subtle shake over rough surfaces, third-person distance 4.5 m (vehicle length 2.658 m [S2]). The frame they must fit is 30 fps at 1280×720 internal [S56].

## 9. Test cases (to run once engine exists)
1. Flat road: 0–40 km/h time matches 8–10 s laden; top speed ≤ 63–65 km/h.
2. 15 % slope: full-load hill start succeeds, slowly; 20 % slope: fails (gradeability 15 % [S2]).
3. Braking 40→0 km/h: 12–16 m dry.
4. Constant 20 km/h circle test: radius ≈ 3–4 m; at 35 km/h and full lock: inner wheel lifts; no flip with assist on.
5. Collision vs `cycle_rickshaw` and vs `bus_city`: damage asymmetric as designed.
6. Pothole strip: no solver instability.
7. Replay determinism: same inputs → same final position within 1 cm over 60 s (engine permitting).

## 10. Deliverables for M2 (engine-free libs first, then the Godot adapter)
1. `VehicleDef` loader + CNG def. 2. Wheel/suspension/tyre solver. 3. Powertrain + virtual gearbox. 4. Stability aids + tip-over states. 5. `DowSandboxVehicle`: the minimal drivable CNG-based test actor implementing `IVehicleEntry` with `RequestEnter`, `RequestExit`, `HandOverInput`, `SuspendInput`, `ResumeInput`, and `ReleaseInput`. The driving controller and the vehicle camera hooks start when `HandOverInput` returns and stop on `ReleaseInput`. On-foot control, interaction, and entry/exit stay with Gameplay. 6. Simple damage tiers 0–2 (cosmetic). 7. Test scene for `DowSandboxVehicle` with straights, slope, pothole strip, and a cone circle. 8. Telemetry overlay (speed, rpm, normal loads, lateral g).
