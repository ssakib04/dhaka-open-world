# Sound design specification — Dhaka Open World

**Version:** 0.1 draft  
**Date:** 4 December 2026 (Asia/Dhaka)  
**Owner:** Audio and Immersion Designer  
**Status:** Initial spec. No assets recorded or committed.

This is the umbrella spec. Details and citations live in the linked documents.

## Intent

DOW should be recognisable as Dhaka with the eyes closed: a horn-forward traffic language, rickshaw bells in the near field, CNG clatter, bus helpers, stacked azan at prayer times, hawker cries in residential lanes, bazaar walla, generators when the power drops, tin-roof rain, and a second city at the launch ghat. It should be loud without being a single undistinguished roar. Quiet is relative: even "quiet" residential night is still an urban night, punctured by events.

The first implemented soundscape is the opening district — **Mirpur 10, Mirpur 11, Pallabi, and Agargaon** (residential lanes, mixed streets, and the corridors that connect them). Old Dhaka alleys and Sadarghat / Buriganga launches are documented for later expansion (Milestone 5), not for the Milestone 3 living-city slice.

## Pillars

1. **Honk-as-language.** Horns and bells are how vehicles talk. Hydraulic horns are legally banned and still present; they are rare per vehicle, common in a dense frame, and must be concurrency-limited.
2. **Layered streets, not one loop.** Distant bed, mid traffic, near pass-bys, immediate bells/voices, plus event spikes (see research doc).
3. **Districts differ.** Mixed-use and corridors are continuously loud; residential and green space are quieter but more intermittent. Old Dhaka alleys need occlusion and slap reverb. Ghats have their own diurnal script.
4. **Clock, weather, and power change the mix, not just a filter.** Azan peaks are measured in real data. Monsoon re-balances timbre and masking; it does not simply lower Leq. Load shedding starts generators.
5. **Speech is Bangladeshi Bangla.** Vendor cries, conductors, and walla are first-class. Wrong-language "South Asian market" beds will not ship.
6. **Licence discipline.** No asset ships without a tracker row. Unknown = `UNVERIFIED - do not use`.

## Ambience summary

| Layer | Design (short) | Detail |
| --- | --- | --- |
| Horn culture | Clusters of presence/anger horns; hydraulic as limited spikes | [dhaka-soundscape-research.md](dhaka-soundscape-research.md) §2, [vehicle-sounds.md](vehicle-sounds.md) |
| Rickshaw bells | Bright near-field, with voice | Research §3 |
| CNG engines | Mid engine, rattle, clutch; local recordings preferred | Research §4, vehicle doc |
| Bus conductors | Destination chants, "chol chol", body slaps | Research §5, dialogue doc |
| Azan | Five daily, overlapping mosques, high priority, respectful | Research §7 |
| Vendor calls / markets | Roaming cries + bazaar beds in Bangla | Research §6, dialogue doc |
| Construction | Day bed in places; illegal-night IR events | Research §10 |
| Generators | State-driven on power cut | Research §11 |
| Rain / monsoon | Roof, street, water, thunder; seasonal Leq stays similar | Research §8 |
| Ghats | Morning arrivals, evening departures, marine horns, porters | Research §9 |

Time-of-day and land-use loudness follow Lee et al. 2025 (city median ~63 dBA LAeq; mixed-use loudest; night ~4–6 dBA lower; azan visible on the diurnal curve). Statutory 2006 limits describe the city that is *supposed* to exist, not the one we are mixing.

## Vehicles

See [vehicle-sounds.md](vehicle-sounds.md) for category IDs, RPM/load/horn/Doppler/surface parameters, cabin leak, and LOD caps.

## Spatial audio and occlusion

See [spatial-audio-design.md](spatial-audio-design.md): zone list, occlusion/portals (leaky interiors, balconies still hear the street), alley reverb, voice LOD, and the mix-state product of time × weather × density × power × listener context.

## Dialogue

See [bengali-dialogue-requirements.md](bengali-dialogue-requirements.md): register map (urban Dhaka default, Standard, Old Dhaka, selected migrant varieties), systemic voice-line stems, casting, and "commission + release" as the only reliable shipping path.

## Integration

See [audio-integration-architecture.md](audio-integration-architecture.md): `evt.*` events, bus tree, ducking, priority 0–100, voice and concurrency caps. Tables: [specs/](specs/README.md). Runtime must be **engine-native** (no paid middleware). Authoring uses open-source tools only.

## Reference and licence

See [reference-library.md](reference-library.md) and [licensing-tracker.md](licensing-tracker.md). Owner policy: **free-licensed audio only** (CC0, CC BY, or equivalent); **no paid tools or libraries**.

- Several **Dhaka or Bangladesh** field recordings on Freesound are **CC0** and may be used as temps or ingredients (short Dhaka traffic bed, a CNG clip, a 3-wheeler start, Dhaka crows, a Khulna rain+mosque bed). They are not a finished city. Religious and identifiable-voice clips stay `proposed` until cultural/legal review.
- **Rejected** (do not use): CC BY-NC items, including the longest Dhaka street bed found (azdipu, "Dhaka Street Sound-Binaural", 18:26, CC BY-NC 4.0); BBC Sound Effects / RemArc (non-commercial public terms; commercial licence would be paid); Epidemic Sound and other paid libraries; ferry horns found only under CC BY-NC.
- CC BY assets (attribution required) are allowed as free-licensed references; wrong-geography clips are temp timbre only, not ship-as-Dhaka.
- A first-area field session (Mirpur / Pallabi / Agargaon streets, interiors, rain on local roofs, vehicle pass-bys) plus a commissioned Bangla VO session remain mandatory for ship quality.

## Out of scope for v0.1

- Interactive music / score.
- Final UI sound pack.
- Implemented runtime (no engine project in the repo yet).
- Binary audio in git.
