# Audio and immersion

**Owner:** Audio & Immersion Designer  
**Reports to:** GTA-1  
**Owned path (repo):** `docs/audio/` only — see [`AGENT_RESPONSIBILITIES.md`](../../AGENT_RESPONSIBILITIES.md)  
**Branch:** `feature/audio` (pull requests into `develop`; never push to `main`)  
**Status:** Milestone 1 research and specification draft. No binary audio. These files are a local draft until a cloud agent commits them.

This directory is the audio plan and provenance pack for Dhaka Open World. It replaces the bootstrap stub that said no plan had been added yet.

## Repo alignment (checked 4 December 2026, Asia/Dhaka)

Inspected [ssakib04/dhaka-open-world](https://github.com/ssakib04/dhaka-open-world) at `813d152` (this SHA is currently the tip of `main`, `develop`, and `feature/audio`):

- **No engine is selected** (ADR-0002). These notes stay engine-neutral. No engine project files, and no Unreal-style `/Content` tree, are proposed until a later ADR accepts an engine.
- Opening playable area: **Mirpur 10, Mirpur 11, Pallabi, and Agargaon**. City-wide research (Old Dhaka, Sadarghat, Farmgate) is kept as context and for Milestone 5, not as the first mix to implement.
- Audio implementation is a **Milestone 3 (Living City)** outcome; this pack is **Milestone 1** research.
- External sounds must also be proposeable to the central register [`ASSET_SOURCES_AND_LICENSES.md`](../../ASSET_SOURCES_AND_LICENSES.md) (Chief Architect–owned). This folder’s [licensing-tracker.md](licensing-tracker.md) is the audio working register; it does not edit that file.

## Free-only policy (owner requirement)

- **Reference and ship only free-licensed audio:** CC0, CC BY (3.0 or 4.0), or another licence that allows free use in a shipped game without a paid fee.
- **Rejected:** CC BY-NC and other non-commercial licences; unpaid commercial libraries; BBC RemArc / BBC Sound Effects (public terms are non-commercial unless a paid commercial licence is bought — and paid licences are also out of policy); Epidemic Sound and similar subscription libraries; any asset whose page could not be licence-checked.
- **No paid tools, middleware, or libraries** in the spec. Use **engine-native audio** once an engine ADR exists, plus **open-source tools** (for example Audacity or Tenacity, Ardour, FFmpeg, SoX). Do not specify Wwise, FMOD, Pro Tools, Reaper-as-required, or other paid stacks.
- Never assume a file is free. Unknown licence = **`UNVERIFIED - do not use`**. CC on a field recording does not automatically clear personality rights or religious-use review (especially azan and identifiable voices).
- Nothing from a reference game is a source (ADR-0003).

## Documents

| Document | Purpose |
| --- | --- |
| [sound-design-spec.md](sound-design-spec.md) | Master specification |
| [dhaka-soundscape-research.md](dhaka-soundscape-research.md) | Cited research (traffic, horns, rickshaws, CNG, buses, vendors, markets, azan, rain, ghats, construction, generators, time of day) |
| [vehicle-sounds.md](vehicle-sounds.md) | Vehicle categories and parameters |
| [spatial-audio-design.md](spatial-audio-design.md) | Zones, occlusion, alley reverb, voice LOD, dynamic mix |
| [bengali-dialogue-requirements.md](bengali-dialogue-requirements.md) | Dialects, voice-line list, casting / recording |
| [audio-integration-architecture.md](audio-integration-architecture.md) | Engine-agnostic events, buses, priority, voice limits |
| [reference-library.md](reference-library.md) | Free/CC reference sources; rejected non-free catalogues; open tools |
| [licensing-tracker.md](licensing-tracker.md) | Per-source table: URL, licence, commercial use, attribution, status |
| [specs/](specs/README.md) | Event, bus, and zone tables (spec data, no binaries) |

## Working rules

- Edit only `docs/audio/`.
- Specs and research only — no `.wav`, `.ogg`, `.mp3`, or other binary audio in git in this pass.
- Do not commit or push from the local draft tree; a cloud agent lands `feature/audio` and opens the PR to `develop`.
