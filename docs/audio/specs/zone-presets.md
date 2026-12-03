# Zone presets (v0)

Gain offsets are relative to a residential daytime bed (0 dB) and follow Lee et al. 2025 medians as a starting spine. Tune in a playable build; do not treat these as a mastering standard.

## Opening area (Milestone 3) — Mirpur 10, Mirpur 11, Pallabi, Agargaon

| Zone ID | Typical use in the first map | Day offset | Night offset | Notes |
| --- | --- | ---: | ---: | --- |
| `zone.residential` | Lane interiors, housing blocks | 0 | −4 to −6 | High IR: hawkers, e-rickshaw horns, generators, dogs |
| `zone.corridor` | Arterials connecting the four places | +8 to +10 | +6 to +8 | Continuous roar, many vehicle stubs |
| `zone.mixed_use` | Shop-house streets, neighbourhood centres | +10 to +12 | +8 to +10 | Loudest median; shops, horns, walla |
| `zone.commercial` | Local markets / bazaar edges | +3 to +5 | +2 to +4 | Market bed + traffic |
| `zone.gbo` | Parks, open edges, quieter compounds | −5 to −8 | −8 to −10 | Birds, distant city |
| `zone.interior_residential` | Apartments, stairwells | (occluded street) | | Fan, TV, tin-roof rain, muffled azan |
| `zone.interior_shop` | Open-front shops | weak occlusion | | Street remains present |
| `zone.mosque` | Mosque courtyard / interior | — | — | Azan source; respectful |
| `zone.silent_marked` | Official / hospital flavour if present in Agargaon | optional | | Research: marked quiet zones are often still loud; default off |
| `zone.industrial` | Only if the opening map actually includes it | +3 to +5 | +2 to +4 | May stay loud at night |

## Later expansion (Milestone 5) — specified, not in the first mix

| Zone ID | Typical use | Day offset | Night offset |
| --- | --- | ---: | ---: |
| `zone.old_dhaka_alley` | Tight lanes, strong early reflections | (street-like, drier sky) | close bells and voices |
| `zone.ghat` | Sadarghat and other launch terminals | own diurnal curve | marine diesels, horns, porters |
| `zone.river` | Open Buriganga | water, distant banks | launch pass-bys |

Blend at boundaries over 5–15 m. Density scalar (0–1) scales spawn and horn rate first, then gain.
