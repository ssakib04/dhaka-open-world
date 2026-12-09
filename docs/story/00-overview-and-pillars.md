# 00 — Overview and Pillars

> Status: DRAFT v0.2 (Story & Mission Designer). Docs: `docs/story/`, `docs/missions/`. Data: `data/missions/`.
> Engine: Godot 4.7.x, Owner-approved pending spike S-0 (ADR-001 on architecture commit `57b2845`). Mission logic is engine-free in `libs/dow_mission`. Godot glue is `game/modules/mission` (`IMissionHost`). This folder does not contain engine code.
> Quality bar: scale, polish and density comparable to top-tier open-world games. **Nothing** here is derived from any existing game's story, characters, or world. The identity below is original and Dhaka-first. Milestone 2 is a smaller slice: see `docs/missions/04-milestone-2-slice.md`.

## 1. Working title
**MOHOLLA** (মহল্লা — "neighbourhood") — working title only. Alternates: *Shohor Jaal* (The City's Web), *Jol-Jam* (Water-Jam), *Bhir* (The Crowd).
Tagline (working): *"The city doesn't stop. Neither do you."*

## 2. Elevator pitch
Dhaka is a city that runs on improvisation: rickshaws threading gridlock, tea-stall adda that decides the day's news, rooftops that double as playgrounds, kitchen markets that feed millions, and generators that hum when the grid goes dark. In **MOHOLLA** you play **Nila Haque**, a former CNG-garage dispatcher, and **Imran Sheikh**, a rickshaw-garage mechanic and rooftop kite champion, who discover that the "water-logging" which drowns their neighbourhood every monsoon is not only an act of nature. A fictional development-and-transport conglomerate is profiting from blocked drains, rented pumps, and a hollowed-out drainage fund. The game is a crime-flavoured, community-driven drama about **infrastructure, dignity of work, and who the city belongs to**.

## 3. Pillars
1. **The City Is the Protagonist.** Traffic, weather, power cuts, and crowds are core gameplay systems and narrative engines, not backdrops.
2. **Hustle, Not Gunplay.** Conflict is mostly social, logistical, and mobility-driven (routes, favours, timing, reputation). Violence exists but is rare, consequential, and never the default verb. No glorification of real communal or political violence.
3. **Mohollar Dol (the Neighbourhood Crew).** Power comes from community: tea-stall owners, rickshaw pullers, shopkeepers, students, retired clerks. Reputation is earned per neighbourhood.
4. **Layered Vertical City.** Street level, rickshaw lanes, rooftops, elevated metro, underpasses, canals. Verticality is a first-class traversal and storytelling space.
5. **Authentic, Warm, and Funny.** Dhaka humour (dry, teasing, self-deprecating), Bangla/English code-switching, regional dialects respected, no poverty-porn.
6. **Original Identity.** The plot, cast, and antagonist organisations are fictional. Real Dhaka landmarks and brands may appear when that helps the city read as itself (Owner decision, ADR-009): depicted accurately, not defamed, and with a licence note before any logo artwork. The checklist is `docs/story/05-cultural-authenticity-checklist.md`. Uncertain geography stays `[TV-GEO]`.

## 4. Tone
- **Overall:** grounded, humane, wry, tense when it counts. Think "social thriller with comedy of manners", not pulp.
- **Humour:** situational and conversational (bargaining, rickshaw-puller commentary, adda banter). Never punching down at class, religion, region, gender or disability.
- **Stakes:** personal and civic (home, livelihood, flooded streets, trust), escalating to citywide.
- **Violence:** low-frequency, non-gratuitous, mostly consequence-driven; options for non-lethal resolution. Crime depicted is fictional-organisation-based.
- **Rating target (proposal):** Mature (16+/17+) — TO CONFIRM with GTA-1.

## 5. Themes
| ID | Theme | Expression in play |
|----|-------|--------------------|
| TH-01 | Infrastructure & water | Waterlogging, drains, pumps, canals, metro pillars; weather affects missions |
| TH-02 | Work & dignity | Rickshaw/CNG economy, tiffin runners, bazar traders, clerks; fare/wage systems |
| TH-03 | Community vs. extraction | Neighbourhood solidarity vs. a fictional syndicate collecting "tolls" |
| TH-04 | Memory & records | The Ledger (Khata), archives, forgotten files, oral history from tea stalls |
| TH-05 | Light & dark | Load-shedding, generators, candles, rooftop night life, phone torches |
| TH-06 | Belonging & migration | People from many districts; the city as a mosaic of dialects |
| TH-07 | Youth & future | Students, gig workers, rooftop kids, ambition vs. obligation |

## 6. What makes it distinct (differentiators)
- **Mobility ecosystem:** rickshaw, CNG auto, tempo, leguna (bus), motorbike, bicycle, van, ferry-less; navigation via lanes (*goli*), footbridges, rooftops. Each vehicle class has distinct handling and economy.
- **Weather as mission mechanic:** monsoon waterlogging changes road graph, vehicle viability, NPC behaviour and mission variants.
- **Load-shedding as dynamic world state:** per-neighbourhood power-cut schedule changes lighting, shop operation, generators noise, stealth, crowd distribution.
- **Adda system:** tea-stall conversations are a gameplay layer (rumours → leads → mission variants).
- **Reputation by neighbourhood (Moholla Standing)** rather than a global wanted-only model.
- **Rooftop layer:** kite flying, cricket, clotheslines, water tanks, parkour-lite traversal, shared stairwell culture.
- **Bilingual presentation:** Bangla primary VO with English subtitles; English UI option; code-switching in dialogue is authentic, not decoration.

## 7. Original identity statement (for legal/IP review)
- Fictional entities: *Shurjo Nagar Group (SNG)*, *Pathkoli Samity (PKS)*, *Directorate of Urban Water Works (DUWW)* and its *Jol Bhaban* HQ, *Radio Jhilmil FM*, *Metro Patrol* (generic police stand-in), *Apon Pump & Power Ltd*.
- All characters are fictional; any resemblance to real persons is unintentional. No real politicians or parties are depicted, and no real person, party, or brand is the villain or shown in a defamatory way.
- Real landmarks (the Mirpur 10 circle, metro stations, markets, footbridges) may be named and placed once the Geo Researcher verifies them. Real shop and brand names may appear on signage and in dialogue on the same terms. Antagonist companies, the corrupt agency, and the radio station stay fictional so the crime plot does not land on a real organisation. See `docs/story/04-environmental-storytelling.md`.
- No story beats, character archetypes-by-name, or mission structures are lifted from other games; mission archetypes are generic (chase, stealth, escort, social).

## 8. Document map
- `docs/story/01-storyline.md` — three-act arc, antagonists, endings
- `docs/story/02-characters.md` — cast (CH-xxx)
- `docs/story/03-narrative-progression.md` — chapters, gating, narrative events
- `docs/story/04-environmental-storytelling.md`
- `docs/story/05-cultural-authenticity-checklist.md`
- `docs/missions/00-mission-framework.md` — types, rules, data format
- `docs/missions/01-main-mission-concepts.md` — M-001…M-010 (Mirpur 10/11, Pallabi, Agargaon)
- `docs/missions/02-side-activities.md` — SA-001…SA-010
- `docs/missions/03-neighbourhood-activities.md` — locations (L-xxx), NPC placement, hooks
- `docs/missions/04-milestone-2-slice.md` — playable Mirpur 10 core subset and budgets
- `data/missions/` — JSON for that subset (`M-004`, `SA-002`, `SA-008`)

## 9. ID conventions
| Prefix | Meaning | Example |
|--------|---------|---------|
| `M-###` | Main mission | M-001 |
| `SM-###` | Story-adjacent sub-mission (optional) | SM-001 |
| `SA-###` | Side activity | SA-003 |
| `NE-###` | Narrative event (world/ambient/scripted) | NE-002 |
| `CH-###` | Character | CH-001 |
| `L-###` | Location / point of interest | L-010 |
| `AREA-xx` | Neighbourhood area | AREA-MIR10 |
| `CHAP-##` | Chapter | CHAP-03 |
| `FAC-xx` | Faction | FAC-PKS |
| `ITEM-###` | Story item | ITEM-001 |
| `FLAG_*` / `VAR_*` | Story flags / numeric variables | FLAG_M003_DONE |

## 10. Verification tag convention
Any real-world specific not certain is annotated **`TO VERIFY with DOW Geo Researcher`** (abbrev. `[TV-GEO]`). Cultural/language specifics needing a native-speaker pass use `[TV-LANG]`; legal/brand specifics use `[TV-LEGAL]`.
