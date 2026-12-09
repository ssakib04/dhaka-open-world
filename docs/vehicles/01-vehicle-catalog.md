# 01 — Vehicle catalog (real-world baselines)

Legend: **[SRC]** sourced · **[SRC-2]** secondary/conflicting · **[EST]** my estimate · TBD not found. `[S#]` → `07-sources.md`.
Units: mm, kg, kW, N·m, km/h. "Laden" = kerb + driver + typical load. In-game values derived from these live in `02-vehicle-architecture.md`.

## 1. Master table

| ID | Vehicle | L × W × H (mm) | Wheelbase | Kerb mass | Laden mass | Power / torque | Max speed | Turning | Seats (real / typical Dhaka load) |
|---|---|---|---|---|---|---|---|---|---|
| `cng_auto` | CNG auto-rickshaw (Bajaj RE 4S CNG class) | 2658 × 1300 × 1700 [SRC S2] | 2000 [SRC S2] | 398 [SRC S2]; 362 [SRC-2 S4] | ≈590 [EST: 398 + driver 70 + 2×60] | 6.55 kW @5000 rpm, 14.5 N·m @3500 [SRC S1] (S4 claims 8.1 kW/18 N·m [SRC-2]) | 63–65 [SRC S2,S3] | radius TBD; [EST] ≈3.0–3.5 m (single front wheel, 2.0 m WB) | driver + 3 [SRC-2 S4]; Dhaka often 3–4 pax |
| `cycle_rickshaw` | Dhaka cycle rickshaw | 2400 × 1100 × 1740–1830 [SRC S5,S6] | TBD; [EST] ≈1.7 m | ≈90–92 [SRC S5,S9] | ≈280 [EST: 90 + rider 65 + 2×60] | human; sustained ≈100–150 W [EST, general ergonomics, not sourced] | 5–12 [SRC S7]; 10–12 in Dhaka [SRC S8] | [EST] radius ≈3–4 m | rider + 2 [SRC S5,S7]; freight ≤250 kg [SRC S7] |
| `leguna` | Leguna / human hauler | TBD; [EST] ≈4500–5400 × 1600–1850 × 2000–2200 (proxy: Tata Yodha 5350×1860, S36) | [EST] ≈3000–3300 (proxies S36,S37) | [EST] ≈1300–1900 (base 1–1.5 t-payload chassis [SRC S28]; Yodha kerb 1850 [S36]) | [EST] kerb + 12–14 pax (~900 kg) | [EST] 40–65 kW class (Yodha 64 kW/250 N·m is a proxy, S36; many are older CNG-converted, S30) | TBD; [EST] 50–70 | [EST] turn dia ≈12–13 m (Yodha 12.5 m, S36) | 11–14 [SRC S28,S29]; 10–12 inside + riders hanging outside [SRC S30] |
| `bus_city` | Dhaka city bus (single-deck, ~10.8–11.2 m) | 10 815 × 2580 × 1890 [SRC S16 Tata LPO 1616]; 11 187 long [SRC-2 S17 Viking] | 5700 [S16]; 5639 [S17] | chassis 4800; kerb listed "9830 (max)" [SRC S16; label ambiguous → treat ≈9.8 t as upper kerb [EST]] | up to GVW 16 200 [SRC S16,S17] | 119 kW (160 hp), 569 N·m @1400 [SRC S16]; Viking 197 hp/700 N·m [SRC-2 S17] | 107 (design) [SRC S16]; in-city [EST] 30–50 | S16 lists "turning circle radius 24 000 mm" — likely actually diameter; **TBD, verify**; [EST] ≈ 20–24 m diameter | 52+D [SRC S16]; planned 12 m 52-seat buses [S18]; standing crush loads [EST] |
| `bus_dd` | BRTC double-decker (Ashok Leyland Titan) | length 9215 [SRC-2 S11] (older variant 8890, S12); W/H TBD [EST ≈2500 / ≈4400] | 5080 [SRC-2 S12 older variant] | TBD [EST ≈8–9 t] | GVW 16 200 [SRC-2 S12] | 160 hp [S11] / 132 PS [S12] older; [SRC-2] | 75 [SRC-2 S12]; [EST] 25–45 in city | TBD; [EST] ≈22 m dia | 82 seats + 50 standing [SRC S10] |
| `bus_artic` | Articulated bus (BRTC Ashok Leyland, 2013) | length TBD [EST ≈18 m; BRT plan 18 m, S19] | TBD | TBD | TBD | TBD | TBD | TBD [EST: ≈25 m turn dia] | 58 seats / ≈130 total [SRC S13,S14]; standing ≈70 [S15] |
| `bus_brt` | "BRT" bus (deferred catalog entry) | **Out of scope for the present-day opening area** (no BRT there). Sourced fleet status, unchanged: the 18 m articulated BRT fleet was never bought [S20,S22]. Corridor (Gazipur–Airport, 20.5 km) is open to all traffic; BRTC AC buses ran there from Dec 2024 [S21,S22]. Planned: 18 m, 140–160 pax, RHD, 3 right-side doors, ~25 km/h [S19] | | | | | | | |
| `car_premio` | Toyota Premio / Allion (T260, 1.5 L) | 4595 / 4590 × 1695 × 1475 [SRC S23,S24] | 2700 [S23] | 1200 [S23] (1.8 L: 1230–1270) | ≈1400 [EST: +4 occupants ≈ 200 kg] | 80 kW @6000, 136 N·m @4800 [S23]; 1.8 L 105–112 kW [S23] | TBD; [EST] ≈170 (not relevant in city) | min radius 5.3 m [SRC S23,S24] | 5 [S23] |
| `car_axio` | Toyota Axio (E160, 1.5 L) | 4400 × 1695 × 1475 [S25 SRC-2] | 2600 [S25] | 1140 [S25 SRC-2] | ≈1340 [EST] | ≈109 hp (80 kW), 141 N·m [S25 SRC-2] | TBD (site says 150 – unreliable) | S25 says 4.9 m (suspicious, since Premio's official figure is 5.3 m); **use [EST] ≈5.0–5.2 m radius** | 5 [S25] |
| `moto_125` | 125 cc commuter motorcycle (Honda CB Shine SP) | 2012 × 762 × 1090 [S27 SRC-2] | 1266 [S27] | 123 [S27] | ≈123 + rider 70 + pillion 60 ≈ 250 [EST] | 10.57 bhp (7.9 kW) @7500, 10.3 N·m @5500 [S27] | ≈93 [S27] | [EST] min radius ≈2 m | 2 (often 3 in Dhaka [EST, anecdotal]) |
| `truck_medium` | Tata LPT 1613 / Ashok Leyland Tusker 1616 IL (medium trucks) | TBD per body; WB 4855/5195 (Tata) [S34]; 4330/4700/5334 (AL) [S35]; cargo lengths 18/20/24 ft [S35] | see left | TBD [EST ≈6–7 t chassis+body] | GVW 16 200 [S34,S35] | Tata: 136 hp, 490 N·m (5675 cc) [S34]; AL: 160 hp, 550 N·m (5759 cc) [S35] | TBD [EST] 70–80 | TBD [EST] ≈20 m dia | 2–3 |
| `pickup_light` | Tata Yodha 31 SC | 5350 × 1860 × 1810 [SRC S36] | 3150 [S36] | 1850 [S36] | up to GVW 3350 [S36] (payload 1500) | 64 kW (85 hp), 250 N·m [S36] | TBD; (Xenon/Bolero list 80 [S37]) | turning circle 12.5 m [S36] | 2–3 |
| `pickup_mid` | Mahindra Bolero Maxx HD (open deck) | 5345 × 1800 × 1950 [S37] | 3290 [S37] | TBD | GVW 3895 [S37] | 80 hp, 220 N·m [S37] | 80 [S37] | TBD | D+2 |
| `pickup_4x4` | Toyota Hilux (GUN125) | 5340 × 1855 × 1800 [S38 SRC-2] | 3085 [S38] | TBD ("full weight 2080" as listed [S38]) | payload 860–920 [S39] | 150 hp, 400 N·m [S39] | TBD | dia 6.4 m (as listed [S38]) | 5 |
| `ambulance_hiace` | Toyota HiAce ambulance base (standard body) | 4695 × 1695 × 1980 [SRC S33] | 2570 [S33] | 1835–1920 diesel [S33] | GVW 3050 [S33]; laden [EST] ≈2300 | 2.5 L diesel 75 kW, 260 N·m [S33] (petrol 111 kW/241 N·m) | TBD | min radius 5.0 m (front)/6.2 m as listed [S33] | driver + crew + patient |

Not yet researched (TBD, add later): Yamaha/Suzuki/Bajaj performance motorcycles; e-rickshaw "easy bike" (3 pax [S31], dimensions TBD); rickshaw van / handcart; microbus (Toyota Noah/HiAce passenger); Mahindra diesel auto tempo (≈5 pax [S31]); minibus (Eicher/Isuzu); CNG taxi/sedan; bicycles. The metro train is not a road vehicle in this catalog. MRT Line-6's elevated viaduct through the opening area is a road-graph constraint in `04` and `06` [S55].

## 2. Per-vehicle notes (behaviour in Dhaka traffic)

### CNG auto-rickshaw — `cng_auto`
- Single-cylinder 199 cc four-stroke with a monocoque body, single front wheel, two driven rear wheels, hydraulic drum brakes, 4.00-8 tyres [S2]. Gradeability 15 % [S2].
- Low power-to-mass: ≈11 W/kg laden [EST]. My steady-state check: at 63 km/h I estimate ≈5.6 kW is needed at the wheels (CdA ≈ 1.1 m², Crr 0.02, mass 588 kg) vs. ≈5.6 kW available (6.55 kW × 0.85 driveline efficiency) — consistent with the quoted 63 km/h top speed. This is an **[EST]** sanity check, not a measured result.
- Behaviour: plies the whole road width, weaves through gaps, uses its narrow width (1.3 m) to filter between larger vehicles; drivers self-report weaving (49 %), racing (55 %) and failing to yield (44 %) in a 2013 Dhaka survey of leguna/CNG drivers [S49]. Door cage/curtains; passengers hang bags. (The survey is self-reported, 2013, n=500.)
- Tip-over risk: three-wheeler tipping line runs from the front wheel to a rear wheel. With CoM ≈0.6 m high, 0.55 m half-track, 2.0 m WB, CoM at ≈55 % of WB rearwards [all EST], lateral acceleration to tip ≈0.49 g **[EST]** (calc in `02`).

### Cycle rickshaw — `cycle_rickshaw`
- ≈2.4 m × 1.1 m, ≈90 kg [S5,S9], 174–183 cm tall including hood [S6]; high CoG and wind exposure cause toppling risk and block the puller's rear view [S6]. Design has barely changed since the 1930s [S6]. Passenger seat/hood are ≈49 % of the weight [S9].
- Speed 5–12 km/h [S7]; 10–12 km/h in Dhaka [S8]. Brakes are only adequate for ≈10 km/h [S8].
- Traffic effect: mean speed falls with rickshaw presence: 11 km/h vs 20 km/h on rickshaw-free roads [S44]; NMVs ≈20 % of vehicles at a studied intersection, reducing mean speed by 25 % and throughput by 30 % [S45]; they hug the curb lane and mix with motor traffic at intersections [S45].
- Rickshaw art (back plates, tassels, flower vases, cages) is a recognised cultural feature [S5] → asset requirement.

### Leguna / human hauler — `leguna`
- Converted light-truck chassis with two facing benches and a locally-built body; 11–14 seats [S28,S29]; structurally unstable, ill-suited to passenger use, racing tendency, many unfit/unlicensed [S29,S30]. ≈2 478 registered in Dhaka in 2018 [S29]; ≈30 000 illegal units claimed in 2024 [S30]. Typical routes: Mirpur-1–Mohakhali, Khilgaon–Gulistan, Mirpur-2–Farmgate, Mohammadpur–Farmgate [S29].
- Overloaded: 10–12 inside, 2 more beside driver, 2–3 clinging outside [S30]; frequent stalling [S30].
- Game implications: high CoG → strong roll model [EST]; erratic stops; aggressive merging.

### City bus — `bus_city`
- Reference chassis: Tata LPO 1616 (10.8 m, 52+D, 160 hp, GVW 16.2 t, air S-cam brakes, 10R20) [S16]. Real Dhaka local-bus fleet is mixed (Ashok Leyland, Tata, Eicher etc.) and heavily dented; exact fleet mix TBD.
- Plans for 12 m 52-seat franchised buses [S18]. Buses run "route-by-route" and race for passengers (behaviour note, [EST] from general reporting; racing among light vehicles is 55 % self-reported [S49]).
- Behaviour: stops anywhere along the curb to board/alight, blocks the left lane; wide swept path; slow acceleration (P/m ≈ 119 kW/ ≈10–16 t ≈ 7–12 W/kg **[EST]**).

### Double-decker — `bus_dd`
- 82 seats + 50 standing [S10]; BRTC and "University Bus" operators run (ex-BRTC) double-deckers [S13]. Height not sourced; double-decker body height ≈4.4 m is an [EST]; low-bridge/overhead-wire clearance matters for World Gen.

### Articulated / BRT — `bus_artic`, `bus_brt`
- BRTC bought 50 articulated Ashok Leylands in 2012–13 [S13,S14]. The planned 18 m BRT fleet (140–160 pax; platoons of 3; ~25 km/h average; right-hand doors) was dropped; as of Oct–Nov 2025 no BRT buses were bought and the corridor is open to all vehicles [S19,S20,S22]. **Project decision:** the era is present-day Dhaka, and the opening area (Mirpur 10, Mirpur 11, Pallabi, Agargaon) has no BRT. `bus_brt` stays in this table as a deferred catalog entry and is out of scope until a later area. The Gazipur–Airport corridor is outside the opening area (expansion is Milestone 5).
- Dedicated lane widths 3.5 m (3.0 m at stations); NMT lane 2.5–4.5 m; footpath 1.5–3.0 m [S19] — useful reference for road profiles.

### Toyota Premio / Allion / Axio — `car_premio`, `car_axio`
- The most common private sedans in Bangladesh buying guides: Premio/Allion are twins (T260, 2007–2021), Axio is the smaller sedan (2012–2025); nearly all are reconditioned imports [S26]. (Counts of cars on the road: TBD.)
- Premio/Allion: McPherson front, torsion-beam rear, CVT, front disc/rear drum, 185/65R15 [S23].
- Behaviour: no sourced data on private-car driver behaviour (the Dhaka survey [S49] covered mainly leguna and CNG drivers); treat as TBD and use a [TUNE] "moderately assertive" persona.

### Motorcycles — `moto_125`
- 125 cc commuters dominate (Honda CB Shine SP as example) [S27]. Motorcycle trip share rose from 3.4 % (2014) to 9.5 % (2023) [S42]. Filtering/lane-splitting behaviour is expected [EST].

### Trucks / pickups — `truck_medium`, `pickup_*`
- Medium trucks at 16.2 t GVW (Tata LPT 1613, AL Tusker 1616 IL) [S34,S35]. Dhaka restricts heavy trucks by time of day (policy detail TBD — not researched).
- Pickups: Tata Yodha (1.5 t payload) [S36], Bolero Maxx (2 t) [S37], Hilux [S38,S39].

### Ambulance — `ambulance_hiace`
- Toyota HiAce standard-body diesel [S33]. Siren behaviour: other vehicles partially yield by squeezing aside (design [TUNE], see `04`). Dhaka ambulance dimensions beyond the base vehicle: TBD.

## 3. Fleet-mix hints for spawn weights (trip shares, NOT vehicle counts)

2023 Greater Dhaka household survey (% of trips): walking 35.3, rickshaw 30.1, motorcycle 9.5, bus 9.2, CNG 6.1, car 6, leguna 1.5 [S43, citing JICA 2023]; bus+minibus 7.0 % and leguna/tempo 1.1 % when walking is included [S42]. Earlier ADB figure: 47 % of trips by bus, 14 % car [S40, different basis]. **Use**: only to seed relative weights; actual on-road counts differ because buses carry many people per vehicle. Calibration data needed: vehicle-count composition per road class (TBD, could be extracted from VISSIM studies [S45,S46] if we obtain their tables).
