# Spatial audio, occlusion, and dynamic environment mix

**Version:** 0.1 draft  
**Date:** 4 December 2026 (Asia/Dhaka)  
**Compatibility:** Engine-agnostic, as required by ADR-0002 (no engine is selected). Implement later with **engine-native audio only**. Paid middleware (Wwise, FMOD, and similar) is out of policy. Open-source tools for authoring are listed in [reference-library.md](reference-library.md).

## 1. Goals

- Make streets, alleys, interiors, mosques, markets, and ghats *feel* like different rooms of one city, not one loud loop with a low-pass.
- Keep horns, bells, azan, and vendor calls spatially readable at close range.
- Stay within a modest voice budget on mid-spec hardware (see integration architecture).
- Drive the mix from **time of day**, **weather**, and **district density / land use**, using the Lee et al. 2025 patterns as the loudness spine.

## 2. Zone taxonomy

Zones are volumes (or tagged regions) that set a **bed preset**, **reverb send**, **occlusion material**, **density scalar**, and **allowed emitter classes**.

| Zone ID | Examples | Bed / spatial intent |
| --- | --- | --- |
| `zone.corridor` | Farmgate, Airport Road, flyovers | Highest L1, many vehicle stubs, short outdoor reverb, low IR feel (constant roar) |
| `zone.mixed_use` | Nilkhet, Kuril-like fabric, shop-house streets | Loudest median beds; shops, loudspeakers, horns, walla |
| `zone.commercial` | New Market, Karwan Bazar edges | Market beds + traffic; heavy midrange |
| `zone.residential` | Dhanmondi lanes, Mirpur blocks | Lower L0; higher IR: hawkers, e-rickshaw horns, generators, dogs, occasional construction |
| `zone.old_dhaka_alley` | Tight Old Dhaka lanes | Strong early reflections, occluded sky, close bells and voices, thin slice of distant roar |
| `zone.gbo` | Parks, lake edges, cantonment-adjacent green | Quietest bed; birds, distant city, high IR from occasional aircraft or road |
| `zone.ghat` | Sadarghat and other launch terminals | Marine diesels, horns, water, porters, megaphones; own diurnal curve |
| `zone.river` | Buriganga open water | Water, distant banks, launch pass-bys, wide reflections |
| `zone.industrial` | Southern industrial / informal edges | Workshops, generators, trucks; may be loud at night |
| `zone.interior_residential` | Apartments, stairwells | Heavy occlusion of street; fan, TV, neighbour, courtyard tin-roof rain, muffled azan |
| `zone.interior_shop` | Open-front shops | Weak occlusion; shop music / fan / bargaining in front, street still present |
| `zone.mosque` | Mosque courtyard / interior | Azan source or near-field; respectful tone; interior decay longer and darker |
| `zone.silent_marked` | Hospitals, some official precincts | Flavour signage only unless design opts into a reduced-horn mix; research says many are still loud |

Blend at boundaries over 5–15 m so the listener never hears a bed swap.

**Density scalar** (0–1) is taken from land-use type plus live traffic / crowd counts. It scales L1/L2 spawn rates, horn rate, and vendor density. Suggested relative bed loudness offsets versus a residential day bed (0 dB):

| Zone | Day offset | Night offset |
| --- | ---: | ---: |
| Mixed-use | +10 to +12 dB | +8 to +10 dB |
| Corridor | +8 to +10 dB | +6 to +8 dB |
| Commercial / industrial | +3 to +5 dB | +2 to +4 dB |
| Residential | 0 | −4 to −6 dB |
| GBO | −5 to −8 dB | −8 to −10 dB |

These follow Lee et al. medians (mixed 72.9, corridor 69.8, commercial 64.5, residential 60.8, GBO 54.9; night generally ~4–6 dBA lower). They are starting gains, not a mastering standard.

## 3. Occlusion and obstruction

Use a cheap trace (or baked portal) from each important emitter to the listener:

- **Occlusion** (full wall / building): attenuate highs first (e.g. −12 to −24 dB above 2–4 kHz), overall −6 to −18 dB, increase wet send slightly (sound arrives via alleys).
- **Obstruction** (vehicles, crowds, tin fences): milder high-frequency loss, short comb/slap optional.
- **Portals:** open shop fronts, broken walls, and rickshaw-width alleys should leak a surprising amount of street — Dhaka interiors are rarely well sealed.
- **Vertical:** high-rises still receive azan and horns from the street; do not mute the city just because the listener is on a 7th-floor balcony (the Daily Star hawker piece literally describes cries hitting a seventh-floor balcony).

Priority emitters (dialogue, azan near-field, player-vehicle, emergency siren) always get a trace. Bed layers use zone presets, not per-source traces.

## 4. Reverb and alleys

| Space | Early reflections | Decay | Character |
| --- | --- | --- | --- |
| Open corridor / flyover | Few, delayed from facades | Short | Dry, Doppler-friendly |
| Mixed street with shop fronts | Medium, metallic / glass | Short–medium | Busy, mid-forward |
| Old Dhaka alley | Strong, tight, hard plaster / brick | Medium, narrow-band | Voices and bells slap; engines boom |
| Covered bazaar | Dense, mid-cluttered | Medium | Walla becomes a room tone |
| Mosque interior | Longer, darker, respectful | Longer | No cartoon cathedral unless the space is actually large |
| Apartment stairwell | Tight, hard | Short | Neighbour and street leak |
| Ghat / under-launch | Metallic / hollow pontoon | Short–medium + water | Horns bloom over water |

A simple scheme is enough at this stage: 3–5 shared reverb buses (outdoor short, alley, indoor small, indoor large/mosque, waterfront) with zone send levels.

## 5. Voice LOD (dialogue and calls)

| Distance / state | Treatment |
| --- | --- |
| 0–8 m, on-screen | Full monologue / bark, dry-ish, occlusion traces |
| 8–20 m | Shorter barks, slightly thinner; vendor cries still intelligible |
| 20–40 m | Unintelligible walla or muffled cry; no unique line needed |
| > 40 m or off-budget | Merge into crowd / market bed |
| Interior listener, street speaker | Occluded, no subtitle unless a design exception |

Crowd walla must be **Bangladeshi Bangla** beds, not reused Hindi / generic "Asian crowd" packs. Unique lines virtualize before beds.

## 6. Dynamic mix: time, weather, density

A single **mix state** is the product of:

1. `time_of_day` (including azan windows)  
2. `weather` (clear, light rain, monsoon downpour, thunder, flooded street)  
3. `zone` + `density`  
4. `power_state` (grid on / load shedding → generators)  
5. `listener_context` (on foot, in open CNG, in car, indoor, on a launch)

**Time:** see the recipe table in the soundscape research doc. Night lowers beds but raises relative IR (individual horns, dogs, construction, generators poke through). Azan windows raise mosque sends and modestly duck L0/L1.

**Weather:** rain adds roof / street / water layers and a mid-mask; thunder is a brief duck. Do not lower the whole city 10 dB just because it is the wet season (Lee et al.: sound similar across seasons). Flooded streets add wade/splash and more strained vehicle load.

**Density:** scales spawn rates and horn rate first, gain second. A residential lane at night with three e-rickshaws should be annoying because of intermittency, not because the bed is as loud as Farmgate.

**Load shedding:** generator ensemble in the current zone (few close, more distant), 50 Hz-ish mechanical floor, start/stop events.

**Listener in vehicle:** cabin filter; keep near horns; slightly duck L0.

## 7. Priority snapshot (spatial implications)

When the voice limit is hit, drop in this order: distant walla variations, light-vehicle stubs, mid-field vendors, then L1 loops (replace with louder L0), then near bells. Never drop: player / focus vehicle, current dialogue, emergency siren, in-progress close azan. Full tables are in [audio-integration-architecture.md](audio-integration-architecture.md).

## 8. Implementation constraint (no engine yet)

ADR-0002 forbids engine project files until a later ADR names an engine. When that ADR exists:

- Map events, buses, zones, occlusion traces, concurrency, and mix states in [audio-integration-architecture.md](audio-integration-architecture.md) onto **the engine's built-in audio graph** (native emitters, buses/submixes, attenuation, and a clock for azan / day-night / weather).
- Do not introduce paid audio middleware or paid asset libraries.
- If the native graph is missing a needed primitive (for example a convolution reverb), prefer a small **open-source** library that the engine ADR allows, not a commercial plugin.
- Authoring happens in open tools (Audacity/Tenacity, Ardour, FFmpeg, SoX). Runtime playback is engine-native.

The first mix to implement is the opening area (Mirpur 10, Mirpur 11, Pallabi, Agargaon). Ghat, Old Dhaka alley, and other city-wide zones stay specified for Milestone 5 but are not required in the Milestone 3 living-city slice.
