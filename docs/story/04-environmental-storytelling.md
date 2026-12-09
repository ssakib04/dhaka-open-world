# 04 — Environmental Storytelling

Goal: the city tells the story when no one is talking. Antagonist campaigns (SNG banners, fictional radio ads) stay fictional. Real Dhaka shop signs and brand names may appear when a depiction note exists; do not defame them, and do not commit logo artwork without a licence note (ADR-009, Geo request G8). `[TV-LEGAL]` `[TV-GEO]`

## 1. Principles
- Every block has one "story prop" cluster (a poster wall, a signboard, a radio).
- Props evolve by chapter (e.g., SNG banners multiply in Act II; hand-painted counter-posters appear in Act III).
- Texts are Bangla-first, with English mixed in authentically. Godot's TextServer on the pinned 4.7.x build must shape Bangla conjuncts. Verify that on the M2 Air and on the Windows export. Do not add a paid shaping library. The localisation pipeline itself is still an open question in `docs/missions/00-mission-framework.md`.

## 2. Prop & signage catalogue
| ID | Prop | Details | Story use |
|----|------|---------|-----------|
| ES-01 | Hand-painted shop signs | Lettering styles, tinted tin, fluorescent tubes; some flicker during load-shedding | Texture; flag of power state |
| ES-02 | Cinema-style posters | Fictional films/shows ("Chhaya Shohor" etc.), glued layers with peeling | Layered history |
| ES-03 | Wall graffiti and stencil | Slogans like "Jol chai, Jaal na" (We want water, not nets) in Act III; kids' cricket scores | Community voice |
| ES-04 | Rickshaw art | Painted panels: flowers, film-style figures, birds, landscape; sample fictional slogans; Imran's customised rickshaw | Character; customisation |
| ES-05 | CNG body art/stickers | "Maa-er doa" (mother's blessing) style stickers; fare cards; meter stickers `[TV-LANG]` | Humanises drivers |
| ES-06 | Truck/bus art | Colourful paint, slogans, safety-reminder lines | Traffic character |
| ES-07 | Banners | SNG "Resilient Dhaka" banners (Act I mild, Act II heavy); donation banners | Antagonist presence |
| ES-08 | Radio (Radio Jhilmil FM) | Playlists (fictional songs/original music), news bulletins, RJ talk, adverts for fictional brands | Exposition, world reactivity |
| ES-09 | Tea-stall TVs | Cricket, news ticker, dramas | Event signalling |
| ES-10 | Hanging wires and meters | Wire tangles, transformer boxes; sparks in rain | Infrastructure theme |
| ES-11 | Water-tank rooftops | Plastic tanks, clotheslines, pigeons, kites, antennas | Rooftop culture |
| ES-12 | Waterlogging marks | Brown lines on walls from previous floods; bricks stacked at shop thresholds | Memory of flooding |
| ES-13 | Notice boards | Missing items, tuition ads, flat-for-rent, community meeting notices | Side hooks |
| ES-14 | Metro pillars | Construction hoardings → finished pillars with posters; shifting by chapter `[TV-GEO]` | Time progression |
| ES-15 | Government office notices | Queue tokens, "form available here", tea cups under desks | Satire without defaming |
| ES-16 | Mosque/temple/church presence | Azan audio, hymn/prayer bells, festival decorations (varied faiths); respectful | Cultural fabric |

## 3. Load-shedding presentation
- **Visual:** Sudden dim; shops light candles/rechargeable lamps; phone torches in crowds; generator exhaust.
- **Audio:** Generator drone layers; people calling "ashche?" ("is it coming?"); cheers when power returns.
- **Gameplay:** Stealth bonuses; shopping limited; ATM/card offline; some NPCs relocate.
- **Narrative:** Different neighbourhoods have different schedules, revealing inequality (e.g., rooftop apartments with IPS versus lanes without).

## 4. Monsoon and waterlogging presentation
- **Stages:** `water_level` 0 (dry), 1 (puddles), 2 (ankle/knee in low lanes), 3 (flood; some roads impassable).
- **Visuals:** Floating plastic, kids playing, rickshaws with raised seats, vendors on elevated platforms, bricks as stepping stones.
- **Audio:** Rain on tin roofs, splash, honk muffling.
- **Gameplay:** Vehicle drive-ability by class (rickshaw yes up to L2, CNG L1, motorbike L1), NPC behaviour (people carry shoes), shortcuts via footbridges and rooftops.

## 5. Radio and media script hooks
| Hook ID | Content | Trigger |
|---------|---------|---------|
| RAD-001 | "Raater Shohor" intro; RJ Ayu teases "stories nobody asked about" | Night, any |
| RAD-002 | SNG sponsored segment "Resilient Dhaka" | Act I+ |
| RAD-003 | Weather advisory (fictional Met bulletin) | Pre-M-009 |
| RAD-004 | Caller anecdotes (about flood marks) | Random, Act II |
| RAD-005 | Ledger broadcast | M-010 |

## 6. Rickshaw & CNG art system (technical note)
- Modular decals: panel-set A/B/C (floral, film, scenic), rear panel text slots (Bangla), seat colours.
- Procedural variance per vehicle ID; player customisation unlocks via SA-008 / garage activity.

## 7. Evolution by chapter
| Chapter | Environmental change |
|---------|----------------------|
| I | Normal city with scattered SNG banners; mild flood marks |
| II | SNG banners increase; metro hoardings advance; PKS stand-boards appear |
| III | Counter-posters, community murals, candle vigils, pump-donation banners removed or defaced (non-violent) |
| Epilogue | Ending-specific props (new committee boards, new drainage works, or neglected canals) |
