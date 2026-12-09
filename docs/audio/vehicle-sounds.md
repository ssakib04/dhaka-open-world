# Vehicle sound categories and parameters

**Version:** 0.1 draft  
**Date:** 4 December 2026 (Asia/Dhaka)  
**Depends on:** [dhaka-soundscape-research.md](dhaka-soundscape-research.md), [audio-integration-architecture.md](audio-integration-architecture.md)

Vehicle audio is the backbone of the outdoor mix. Horns are a communication system, not decoration. Parameters below are design targets for an engine-agnostic vehicle sound component (one emitter per vehicle, plus optional cabin listener). Final curves will be tuned in-engine.

## 1. Categories

| ID | Category | Acoustic role | Horn / alert | Notes |
| --- | --- | --- | --- | --- |
| `veh.rickshaw_pedal` | Pedal rickshaw | Quiet drivetrain, loud presence via bell and voice; chain, hub, squeak, canopy flutter, wooden/metal rattle over broken tarmac | Metal bell; driver/helper shout | Signature near-field colour in Old Dhaka and mixed streets |
| `veh.erickshaw` | E-rickshaw / easy bike | High-frequency motor whine, cheap horn, plastic/metal body buzz, often in residential lanes at all hours | Thin, repetitive electric horn | See research on residential intrusion |
| `veh.cng` | CNG auto-rickshaw | Mid engine, clutch/gear, cabin metallic buzz, distinctive three-wheeler pass-by | Electric horn, sometimes harsh | Do not reuse Indian petrol-auto beds as final |
| `veh.motorcycle` | Motorcycle / scooter (private and ride-share) | Short bursts, high RPM, frequent beeps; large population | Small electric horn / beep | Ride-share density is part of modern Dhaka colour |
| `veh.car` | Private car / taxi | Smoother engine; still frequent horn | Electric horn; occasional aftermarket "musical" or hydraulic (illegal colour, rare) | |
| `veh.microbus` | Microbus / laguna / human hauler | Mid diesel, sliding door, rattle, conductor optional | Electric / air | |
| `veh.bus_local` | Local bus | Loud diesel, loose panels, air brake, helper at the door | Air / hydraulic (banned but present) | Highest moving-source impact after trucks |
| `veh.bus_coach` | Intercity / official bus | Slightly tighter body, still diesel-heavy | Air horn | |
| `veh.truck` | Truck / covered van / pickup | Low diesel, unloading bangs, reverse (use sparingly) | Air / hydraulic | Night deliveries raise residential IR |
| `veh.emergency` | Ambulance / fire | Siren + horn + engine | Siren has top priority in its radius | Do not use US/UK siren presets as default |
| `veh.train` | Railway pass-by (e.g. near stations / crossings) | Horn, clatter, crossing bell if present | Locomotive horn | Zone-limited |
| `veh.launch` | Passenger launch / ferry | Large marine diesel, vibration, tannoy, departure horn | Deep horn / siren | Ghat and river zones |
| `veh.country_boat` | Country boat / nouka | Small engine or oars, water slap, timber creak | Occasional horn / voice | Edges of Buriganga and canals |
| `veh.bicycle` | Bicycle | Almost silent; bell; occasional radio | Bicycle bell | |

Pedestrians, street animals, and pushcarts are not vehicles but must share the same near-field "collision avoidance" language (voice, bell, cart rattle).

## 2. Per-vehicle parameter block

Every spawned vehicle should expose at least:

| Parameter | Range / unit | Drives |
| --- | --- | --- |
| `speed_mps` | 0–40+ m/s | Loop crossfade, tyre, Doppler, lod |
| `rpm_norm` | 0–1 (idle–redline) | Engine loop blend, exhaust grit |
| `load` | 0–1 (coast / accel / grade) | Load layer, turbo/exhaust if any, CNG strain |
| `gear` | integer or 0–1 | Transient clunk (CNG, bus, car) |
| `surface` | enum: dry_asphalt, wet_asphalt, broken, brick, metal_plate, flooded, dirt | Tyre / rickshaw wheel / splash |
| `horn_request` | event + horn_type | One-shot; see horn model |
| `horn_type` | `bell`, `electric_short`, `electric_harsh`, `air`, `hydraulic`, `siren` | Sample bank and priority |
| `interior` | bool (listener in/on vehicle) | Cabin filter, engine proximity, exterior bed duck |
| `wear` | 0–1 | Rattle, misfire, loose panel (buses and CNGs run high) |
| `occupant_voice` | optional attached dialogue | Conductor, passenger argument, driver bark |
| `doppler_enabled` | bool | Default on for motor vehicles |

### Engine / RPM model

- Use at least **three** looping layers per motor vehicle: idle, low-mid, high, plus a load/grind layer. Crossfade by `rpm_norm` and `load`, do not pitch a single loop across the full range.
- Starts and stalls are one-shots (especially CNG and buses).
- Mechanical one-shots: gear, indicator (rare / optional), brake hiss (buses/trucks), door, hood, rattly expansion joints on flyovers.
- Doppler: modest for cars, more obvious for bikes and emergency; buses should feel heavy (less cartoon Doppler, more level and filter change).

### Horn model

Horn behaviour is more important than engine fidelity for "this is Dhaka."

- **Rate:** density-scaled. In a jammed mixed-use corridor, many vehicles honk in short clusters, not one long blast each. Residential e-rickshaws: repetitive single beeps.
- **Function tags** (can drive variation): `presence`, `pass_left`, `anger`, `summon` (bus helper), `emergency`.
- **Hydraulic / air horns:** high gain, long decay, high priority, limited concurrency (the mix collapses if ten play at once). Illegal colour, still present.
- **Bells:** do not go through the horn bus limiter the same way; they should cut through at close range with a narrow, bright spectrum.
- **Legal silent-zone flavour:** optional reduced horn rate near marked hospitals / Secretariat — as a design toggle, not as realism (research shows those zones are not actually quiet).

### Cabin vs exterior

When the listener is in a CNG, rickshaw, bus, or car:

- Apply a cabin band-pass (thin doors, lots of leak — Dhaka cabins are not luxury isolated).
- Raise the host vehicle's engine and rattle; duck L0 city bed slightly; keep close horns and bells very present (open-sided rickshaws / CNGs almost don't duck).
- Bus interior: engine vibration, conductor voice, passenger walla, tinny music or phone speaker as optional colour.

## 3. LOD and budgets

| Distance | What plays | What stops |
| --- | --- | --- |
| 0–12 m | Full engine layers, rattles, occupants, horn, tyres, bells | — |
| 12–35 m | Simplified engine + tyre + horn; no cabin detail | Fine mechanical one-shots |
| 35–80 m | One loop + occasional horn; buses/trucks/launches keep identity | Light vehicles virtualize first |
| > 80 m | Merge into L0/L1 bed | Individual emitters culled |

Concurrency caps and priority live in the integration architecture. Rule of thumb for a dense street: **8–12** fully detailed motor vehicles, **4–6** rickshaws/CNGs in the near field, all others folded into beds or simple stubs.

## 4. Weather and surface

- Wet: louder tyre/spray, muffled high end on some engines, metal-plate and flooded-street splash, slower average speed (more horn frustration, not less).
- Broken tarmac / brick lanes: rickshaw and CNG rattle increases with `wear` and speed; this is a local signature.
- Flyover expansion joints: periodic thumps for cars/buses.

## 5. Capture / asset needs (no files in repo yet)

For each motor category, a complete set is: start, idle loop, loop A/B/C by RPM, load layer, shut-down, pass-by (left/right, several speeds), horn bank (short/long), and optional interior. Rickshaws need bell articulations (single, double, roll), chain, and canopy. Launches need horn, idle at pontoon, depart, and hull-water loops.

Until a Dhaka field session exists, only licence-cleared references in the tracker may be used as temps, and geography mismatches must be flagged in the asset name (`TEMP_`, `WRONGREGION_`).
