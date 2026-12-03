# Buses, ducking, priority, and voice caps (v0)

Authoritative numbers live here so they can be tuned without rewriting the architecture prose. See [audio-integration-architecture.md](../audio-integration-architecture.md).

## Bus tree

```
master
├── bus.ui
├── bus.dialogue
├── bus.azan
├── bus.emergency
├── bus.horns
│     ├── bus.horns.hydraulic
│     ├── bus.horns.electric
│     └── bus.horns.bells
├── bus.vehicles
├── bus.foley_world
├── bus.generators
├── bus.construction
├── bus.crowd
├── bus.ambience
│     ├── bus.amb.bed_l0
│     ├── bus.amb.bed_l1
│     ├── bus.amb.weather
│     └── bus.amb.water
└── bus.reverb_sends   (aux: outdoor, alley, indoor_small, indoor_large, waterfront)
```

## Ducking (starting points, dB)

| Trigger | Target | Amount | Shape |
| --- | --- | --- | --- |
| `bus.dialogue` near listener | `bus.ambience`, `bus.crowd` | −2 to −6 | Fast |
| `bus.azan` in window | `bus.amb.bed_l0`, `bus.amb.bed_l1`; light on `bus.vehicles` | −2 to −4 | Slow |
| `bus.emergency` close | most world buses | −4 to −8 | Medium |
| Hydraulic horn close | `bus.ambience`, other horns | short notch | Fast in/out |
| Thunder / launch horn | beds | brief | Fast |
| Interior snapshot | outdoor dry path | via occlusion + snapshot | — |

`bus.ui` is never ducked by world audio.

## Priority (0–100) and caps

| Class | Priority | Concurrency cap (PC mid, starting) | Steal |
| --- | ---: | ---: | --- |
| UI | 100 | separate | — |
| Player / focus vehicle | 95 | 1–2 full graphs | — |
| Story dialogue (future) | 90 | 2 | nearest kept |
| Emergency siren (close) | 88 | 2 | — |
| Azan (active, audible) | 85 | 4–6 mosque emitters | never for a vendor |
| Systemic dialogue < 8 m | 80 | 8 unique | nearest kept |
| Hydraulic / air horn < 20 m | 75 | **2** | mix protection |
| Electric horns | 70–75 | 8 | furthest |
| Close bells / vendor cries < 12 m | 70 | bells 4; unique vendors 6 | furthest |
| Near vehicle engines (full) | 65 | 8–12 detailed | then stub |
| Vehicle stubs | 50 | 16 | |
| Generators / construction close | 60 | gen 4+1 bed; construction 2+1 bed | |
| Mid vehicles / mid vendors | 40 | — | |
| Crowd walla grains | 25 | fold to bed first | |
| L1 beds | 20 | reserved in the 8 bed loops | virtualize |
| L0 / weather / water | 15 | reserved | virtualize last |

Global world voices (excluding UI): **64–96**. Prefer virtualizing loops over hard-stopping them.
