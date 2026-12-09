# Bengali dialogue requirements

**Version:** 0.1 draft  
**Date:** 4 December 2026 (Asia/Dhaka)  
**Coordination:** Audio owns recording specs, event names, and crowd/vendor banks. Narrative / NPC AI owns story lines and systemic barks once those systems exist. This document is the hand-off.

All playable speech in DOW should be **Bangladeshi Bengali** (Bangla) unless a character is specifically not a Bangla speaker. Indian (Kolkata) Standard Bengali is not a drop-in substitute; it is immediately noticeable to a Dhaka audience.

## 1. Dialects and registers

Dhaka is a migrant city. Hashem Sufi, interviewed in *The Daily Star* (21 Feb 2025), estimates that around **75% of people in Dhaka today are from other districts**, each bringing accent and vocabulary into a mixed urban colloquial ([Evolution of the Dhakaiya Bangla](https://www.thedailystar.net/my-dhaka/news/evolution-the-dhakaiya-bangla-3830341)). "Dhakaiya Bangla" in everyday talk is therefore not identical to historical **Dhakaiya Kutti**, a distinct Old Dhaka variety with its own history (rice-husking *kutta* community; often confused in popular description). Sufi notes older urban colloquial mixing Bangla with Hindustani / Persian / Arabic residues (e.g. *baith* for house, *mogor* / *magar* for "but", *ami bi/bhi* for "me too").

Use this register map:

| Register ID | Where it belongs | Casting note |
| --- | --- | --- |
| `reg.scb` | Standard Colloquial Bangla — news, officials, many middle-class speakers, some formal NPC lines | Default for non-localised "neutral" speech |
| `reg.dhaka_urban` | Everyday street Dhaka: mixed migrant features, Banglish code-switching, relaxed morphology | Default for the majority of crowd and incidental NPCs |
| `reg.old_dhaka` | Old Dhaka shopkeepers, some launch/ghat regulars, traditional food streets | Requires coaches / speakers actually familiar with Old Dhaka colloquial; do not invent "Kutti" as comic relief |
| `reg.sylheti` | Migrant workers and some neighbourhood pockets | Use for specific characters, not random flavour; Sylheti is often treated as a separate language — get native speakers |
| `reg.chittagong` | Specific characters | Same caution |
| `reg.barishal_south` | Launch passengers, some traders at Sadarghat | Natural at the ghat |
| `reg.english_banglish` | Students, corporate, ride-share app callouts, some police/official bilingual lines | Keep light; not the default street bed |
| `reg.formal_pa` | Loudspeaker announcements, official tannoy | Clearer diction, more standard |

**Do not** reduce working-class characters to mock accent. **Do not** use Hindi film walla. Urdu/Hindustani flavour belongs only where historically and socially accurate (parts of Old Dhaka), and then with care.

## 2. Performance and content rules

- Address forms: *bhai*, *apa*, *chacha*, *mama*, *sir*, *madam*, *boss* — vary by age and class.
- Traffic language: short, sharp, often overlapping; *aste*, *dan*, *bam*, *ki hoise*, *dekhben*, *chol*.
- No parody of azan, Qur'anic recitation, or prayer. If NPCs mention prayer times, keep it ordinary and respectful.
- Swearing: have a rated bank and a clean bank; do not fill the city with abuse.
- Gender mix in vendors and crowds must reflect real streets (many hawker cries are traditionally male-voiced; markets and interiors need women, and women commuters on buses/launches).
- Record dry (voice only) for systemic barks; some vendor calls may be captured on location for bed texture, then isolated if possible.

## 3. Voice-line list (systemic, v0)

IDs are event stems. Final waves will be `dlg.<stem>.<variant>`. Each stem needs **at least 3–8 variants** (different speakers and takes) to avoid repetition. Lines below are illustrative Bangla; a native writer/coach must revise before recording.

### 3.1 Crowd barks (`dlg.crowd`)

| Stem | Example intent | Notes |
| --- | --- | --- |
| `crowd.bump` | "Aste bhai!" / "Dekhben!" | Pedestrian bump |
| `crowd.near_miss` | "Ki hoise!" / "Are baba!" | Vehicle near-miss |
| `crowd.anger_traffic` | Short horn-adjacent shouts | Keep variants, no long speeches |
| `crowd.laugh` | Short laughs | Mixed ages |
| `crowd.phone` | One-sided mobile fragments | Very short, not intelligible plot |
| `crowd.hail` | Hailing CNG / rickshaw | "CNG!" / "Rickshaw!" / hand-slap + voice |
| `crowd.weather` | Rain grumbles, "sriti, brishti" style asides | Optional |
| `crowd.surprise` | "O ma!" / "Hai Allah" | Careful with religious interjections — ordinary, not punchlines |

### 3.2 Vendor and hawker calls (`dlg.vendor`)

Grounded in documented cries (*murgi*, *jharu*, vegetable/fish hawkers) plus standard city goods. Elongated, sung, or barked deliveries are the point.

| Stem | Commodity / act | Example shape |
| --- | --- | --- |
| `vendor.chicken` | Chicken | "Murgiiii!" |
| `vendor.broom` | Brooms | "Jharuuu!" |
| `vendor.veg` | Mixed vegetables | "Shobji shobji!" / seasonal names (begun, alu, dharosh, etc.) |
| `vendor.fish` | Fish | "Maachhh!" / hilsa when in season |
| `vendor.fruit` | Fruit cart | Seasonal |
| `vendor.tea` | Tea stall / flask | "Cha garam!" |
| `vendor.peanuts` | Peanuts / chana | Short repeated cry |
| `vendor.bread` | Bakery / toast / ruti | |
| `vendor.ice_cream` | Cycle cart | Bell + voice |
| `vendor.junk` | Bottles, papers, *feriwala* | Distinct low cry |
| `vendor.loudspeaker_loop` | Recorded shop / cart PA | Treat as SFX+voice; licence the text and performance |
| `vendor.bargain` | Two-person haggle fragments | Market beds |

Paired "birdsong" vendor duets (two voices in rhythmic alternation) should be recorded as a unit for at least one market set.

### 3.3 Transport workers (`dlg.transit`)

| Stem | Role | Example intent |
| --- | --- | --- |
| `bus.dest.*` | Bus helper | First-area chants: Mirpur-10, Mirpur-11, Pallabi, Agargaon; plus through-routes that leave the opening map once geo confirms them (e.g. Gabtoli). City-wide names (Gulistan, Farmgate, Sadarghat, Motijheel) wait for Milestone 5. |
| `bus.chol` | Bus helper | "Chol chol!" / "Ashen!" |
| `bus.alight` | Bus helper | "Namun!" / "Aste namun" |
| `bus.full` | Bus helper | "Ar jaiga nai" |
| `bus.fare` | Helper / passenger | Short fare dispute fragments |
| `cng.haggle` | CNG driver + passenger | Meter vs. fixed-fare argument (very Dhaka) |
| `cng.where` | Driver | "Kothay jaben?" |
| `rickshaw.bell_voice` | Rickshaw puller | Voice stacked with bell: "Aste", "Dan din" |
| `rickshaw.fare` | Fare talk | Short |
| `ghat.porter` | Sadarghat coolie | Offer to carry bags; price negotiation |
| `ghat.megaphone` | Ticket / destination bark | Processed, slightly overdriven |
| `ghat.launch_crew` | Departure urgency | "Ashen, last call"-style, in Bangla |

### 3.4 Authority and services (`dlg.auth`)

| Stem | Role |
| --- | --- |
| `police.whistle_voice` | Optional short verbal + whistle |
| `police.direct` | "E dik", "thamen" style direction |
| `shop.invite` | Shopkeeper invitation to enter / look |
| `guard.gate` | Building / parking security |

### 3.5 Player-adjacent / systemic (placeholder)

Until gameplay systems exist, reserve stems: `npc.greet`, `npc.farewell`, `npc.hint`, `npc.refuse`, `npc.alarm`, `npc.thanks`. Do not record a large branching story set until narrative provides a script.

## 4. Casting and recording

**Casting**

- Prioritise native Bangladeshi Bangla speakers. For Old Dhaka, Sylheti, Chittagonian, or Barishal registers, hire speakers of those varieties — do not ask a Standard speaker to "put on" the accent without a coach.
- Need a core company of roughly: 8–12 male and 8–12 female adults for crowds and vendors; 4+ older voices; 4+ younger adults; a smaller set of child voices only with full guardian consent and child-performance rules. Bus helpers and many hawkers skew male but must not be the only voices in the city.
- One dialect coach (or two: Standard/urban Dhaka and Old Dhaka) in the session.
- On-camera likeness is not required for systemic barks; still collect **written performance agreements** (work-for-hire or explicit game-licence, worldwide, in perpetuity or a defined term, with fee and credit terms).

**Recording**

- Preferred: studio in Dhaka or with Dhaka-based directors, dry, 48 kHz / 24-bit, stereo or mono close mic plus a backup.
- Optional second pass: location calls in a real (controlled) street or courtyard for vendor beds — still requires consent and a licence from every identifiable speaker.
- Slate every take with stem ID. Deliver a CSV: `event_id, speaker_id, register, take, filename, text, approved`.
- Leave head/tail handle; no music under the dry VO.

**What not to do**

- Do not scrape YouTube, TikTok, or field recordings of unsuspecting vendors or muezzins and ship them, even if a platform licence looks permissive. Personality rights and ethics sit beside copyright.
- Do not use CC-licensed classroom or workshop speech (e.g. "Bengali alphabet" workshop tapes found on Freesound) as crowd beds.
- Do not use CC BY-NC performances in a commercial build.
- Azan: commission or clear specifically; treat as music/religious performance, not a generic SFX.

## 5. Licensing approach (dialogue)

| Source type | Allowed in shipped game? | Condition |
| --- | --- | --- |
| Commissioned studio / location with signed release | Yes | Preferred path |
| Existing free-licensed VO (CC0 / CC BY) in Bengali | Only if accent is Bangladeshi and the speaker release is compatible | Almost none found; most "Bengali" CC clips are workshops, wrong dialect, or NC |
| Freesound / CC voice recordings | Almost never for identifiable speech | See tracker; many are NC or wrong dialect/region |
| BBC RemArc speech, Epidemic Sound, any paid VO library | No | Non-free or non-commercial; rejected under the owner’s free-only policy |
| Temp "scratch" by staff | Internal only | Replace before ship |

Credit performers in a shipping credits list even when a contract does not legally require it, unless a performer asks otherwise.

## 6. Open questions for GTA-1 / narrative / NPC

- Is the player-facing UI language English, Bangla, or bilingual — and does that change how much incidental speech must be subtitled?
- Will there be a named story cast, or only systemic urban speech in the first milestone?
- Child-vendor or child-beggar lines: default recommendation is **not** to record beggar performances; confirm policy.
- Final bus-route and stop list for the opening area (Mirpur 10, Mirpur 11, Pallabi, Agargaon), coordinated with Geo / Vehicles.
- Whether load-shedding, political processions, or wedding PA need dedicated legal/ethical review (procession chants can be politically sensitive).
