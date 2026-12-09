# Event catalog (v0)

Gameplay and world systems fire these names. Audio owns the implementation. Payload always includes a position or attach id unless noted.

| Event | Type | Key params | Fired by (expected) |
| --- | --- | --- | --- |
| `evt.amb.zone_enter` | state | `zone_id` | World / player movement |
| `evt.amb.zone_exit` | state | `zone_id` | World / player movement |
| `evt.amb.rain_layer` | start/stop or intensity | `intensity` 0–1, `surface` | Weather |
| `evt.amb.thunder` | one-shot | `distance` | Weather |
| `evt.mix.set_time` | state | `tod` 0–24, `azan_window` bool | Clock |
| `evt.mix.interior` | snapshot on/off | `integrity` (how sealed) | Listener context |
| `evt.world.azan` | scheduled start/stop | `mosque_id`, `prayer` | Clock |
| `evt.world.power_cut` | state on | `zone_id` | World / narrative |
| `evt.world.power_restore` | state off | `zone_id` | World / narrative |
| `evt.world.construction_set` | start/stop | `set_id`, `night` bool | World |
| `evt.veh.engine_start` | one-shot + loop | `class`, `attach_id` | Vehicles |
| `evt.veh.engine_stop` | one-shot | `class`, `attach_id` | Vehicles |
| `evt.veh.rpm` | continuous params | `rpm_norm`, `load`, `speed_mps`, `surface`, `wear` | Vehicles (tick) |
| `evt.veh.horn` | one-shot | `horn_type`, `function` | Vehicles / AI |
| `evt.veh.bell` | one-shot | `articulation` (single/double/roll) | Rickshaw / bicycle |
| `evt.veh.door` | one-shot | `class` | Vehicles |
| `evt.veh.surface_thump` | one-shot | `surface` | Vehicles (joints, broken road) |
| `evt.dlg.crowd.*` | one-shot | stem from dialogue doc | NPC / crowd |
| `evt.dlg.vendor.*` | one-shot or moving emitter | stem, `register` | Vendors |
| `evt.dlg.transit.*` | one-shot | stem (bus, cng, rickshaw, ghat) | Vehicles / NPC |
| `evt.ui.*` | one-shot | — | UI (out of scope for this draft) |

Vehicle `class` values follow [vehicle-sounds.md](../vehicle-sounds.md) (`veh.rickshaw_pedal`, `veh.cng`, …). Dialogue stems follow [bengali-dialogue-requirements.md](../bengali-dialogue-requirements.md).
