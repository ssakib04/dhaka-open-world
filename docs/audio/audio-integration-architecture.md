# Engine-agnostic audio integration architecture

**Version:** 0.1 draft  
**Date:** 4 December 2026 (Asia/Dhaka)  
**Audience:** audio, gameplay, and engine programmers, once an engine is chosen.

This describes **events, buses, priority, and voice limits** without assuming a game engine (ADR-0002). A thin adapter should map these names onto **engine-native audio** once an engine is accepted. Paid middleware (Wwise, FMOD, and similar) must not be introduced. Table files live under [specs/](specs/README.md).

## 1. Runtime objects

| Object | Responsibility |
| --- | --- |
| **Audio event** | Named trigger (`evt.*`) with payload (position, entity id, gain offsets, tags). One-shot or start/stop for loops. |
| **Emitter** | A world or attached source playing one or more voices. Vehicles, vendors, mosques, generators, beds. |
| **Listener** | Usually the camera or player; later maybe a split cabin listener. |
| **Bus / submix** | A mix node with gain, send, limiter, and ducking. |
| **Zone state** | Current volume preset: bed, reverb send, density, occlusion material. |
| **Mix state** | Time of day, weather, power, listener context (see spatial doc). |
| **Concurrency group** | Cap + steal rule for a class of sounds. |
| **Voice** | One playing wave or procedural node, counted against the limiter. |

Content specs for event names and buses live under [specs/](specs/README.md).

## 2. Event taxonomy

Prefix convention:

| Prefix | Meaning | Example |
| --- | --- | --- |
| `evt.veh.*` | Vehicle start, stop, horn, surface, door | `evt.veh.horn`, `evt.veh.engine_start` |
| `evt.amb.*` | Ambience bed start/stop, weather layer | `evt.amb.zone_enter`, `evt.amb.rain_layer` |
| `evt.dlg.*` | Dialogue / barks | `evt.dlg.vendor.chicken` |
| `evt.world.*` | Azan schedule, generator, construction, PA | `evt.world.azan`, `evt.world.power_cut` |
| `evt.ui.*` | Menu and HUD (out of scope for immersion beds) | `evt.ui.click` |
| `evt.mix.*` | Explicit snapshots | `evt.mix.azan_window`, `evt.mix.interior` |

Gameplay systems should fire **events**, not pick wave files. Audio owns the implementation (random gain/pitch, variation, whether a horn is hydraulic, etc.).

Minimum payload: `position` or `attach_id`, `event_id`, optional `float params` (`rpm_norm`, `density`, `intensity`), optional `string tags` (`horn_type=hydraulic`).

## 3. Bus tree

```
master
├── bus.ui                 (un-occluded, last in chain)
├── bus.dialogue           (barks, conductors, haggling; slight compressor)
├── bus.azan               (scheduled cultural; high priority, gentle duck of beds)
├── bus.emergency          (sirens)
├── bus.horns
│     ├── bus.horns.hydraulic   (tight concurrency + limiter)
│     ├── bus.horns.electric
│     └── bus.horns.bells
├── bus.vehicles           (engines, tyres, rattles)
├── bus.foley_world        (footsteps, carts, planks, objects)
├── bus.generators
├── bus.construction
├── bus.crowd              (walla, mid-field vendors that are not unique lines)
├── bus.ambience
│     ├── bus.amb.bed_l0
│     ├── bus.amb.bed_l1
│     ├── bus.amb.weather
│     └── bus.amb.water
└── bus.reverb_sends       (aux: outdoor, alley, indoor_small, indoor_large, waterfront)
```

Ducking (starting points, in dB, to be tuned):

| Trigger | Ducks | Amount / shape |
| --- | --- | --- |
| `bus.dialogue` near listener | `bus.ambience`, `bus.crowd` | −2 to −6 dB, fast |
| `bus.azan` during window | `bus.amb.bed_l0/l1`, light on `bus.vehicles` | −2 to −4 dB, slow |
| `bus.emergency` close | most world buses | −4 to −8 dB |
| Hydraulic horn close | `bus.ambience`, other horns | short, sharp, then release |
| Interior snapshot | outdoor dry vehicles / beds | via occlusion + snapshot, not only duck |
| Thunder / launch horn | beds | brief |

`bus.ui` is never ducked by world audio.

## 4. Priority and voice limits

Priority is 0 (lowest) to 100 (highest). When a concurrency group or the global voice cap is exceeded, steal the **lowest priority**, then the **quietest / furthest** voice in that priority, then the oldest. Looped beds should **virtualize** (keep their clock, silence the voice) rather than hard-stop when possible.

Suggested priorities:

| Class | Priority | Notes |
| --- | ---: | --- |
| UI | 100 | |
| Player / focus vehicle (the one the listener is in or targeting) | 95 | |
| Story dialogue (future) | 90 | |
| Emergency siren (close) | 88 | |
| Azan (active window, audible) | 85 | Never steal for a vendor |
| Systemic dialogue < 8 m | 80 | |
| Hydraulic / air horn < 20 m | 75 | |
| Close bells, vendor cries < 12 m | 70 | |
| Near vehicle engines | 65 | |
| Generators / construction close | 60 | |
| Mid vehicles, mid vendors | 40 | |
| Crowd walla grains | 25 | |
| L1 beds | 20 | |
| L0 / weather / water loops | 15 | Virtualize last among loops; usually reserved |

Suggested caps (PC mid-spec starting point; scale down for low settings):

| Group | Max voices | Steal |
| --- | ---: | --- |
| Global (excluding UI) | 64–96 | by priority |
| Unique dialogue | 8 | nearest kept |
| Vendor cries (unique) | 6 | |
| Horns electric | 8 | |
| Horns hydraulic / air | 2 | important — mix protection |
| Bells | 4 | |
| Fully detailed vehicles | 8–12 | others stub or bed |
| Vehicle stubs (simple loop) | 16 | |
| Generators | 4 close + 1 bed | |
| Construction sets | 2 close + 1 bed | |
| Bed loops (L0/L1/weather/water/zone) | 8 reserved | do not steal for mid vehicles |
| Azan emitters | 4–6 overlapping mosques | |

Voice LOD (distance folds) is in the spatial and vehicle docs. A stub is one loop + optional horn; it must be cheaper than a full RPM graph.

## 5. Scheduling

- **Azan:** a clock service fires `evt.world.azan` at five daily windows (season-adjustable). Audio spawns or un-mutes mosque emitters and the azan mix snapshot, then releases.
- **Diurnal beds:** `mix state` updates on a short tick (every few seconds or on zone change), not only at discrete hours, so dawn/dusk interpolate.
- **Power cuts:** `evt.world.power_cut` / `power_restore` start generator ensembles in the active zone.
- **Traffic density:** preferably driven by the vehicle sim's actual counts in a radius, with the zone density scalar as a floor/ceiling.

## 6. Data, not hard-coding

All names, caps, and duck amounts should live in tables under [specs/](specs/README.md) so audio can tune without an engine rebuild where the engine allows. Programmers own the playback graph and adapters; audio owns the table values.

## 7. Test hooks (for a future QA pass)

- Solo each bus.
- Force mix states: noon corridor clear, night residential rain, fajr azan, load shedding, Sadarghat departure, interior 7th floor.
- Voice-cap stress: densest mixed-use + rain + azan + player in CNG.
- Confirm no CC BY-NC or `UNVERIFIED` asset can be referenced by a shipped event (hook to the licensing tracker IDs).
