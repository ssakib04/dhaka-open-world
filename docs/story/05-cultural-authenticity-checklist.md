# 05 — Cultural Authenticity & Sensitivity Checklist

Use this at design review, VO review, art review, and QA. Each item is pass/fail with an owner. A native Bangla speaker from Dhaka must sign off `[TV-LANG]`.

## A. Language
- [ ] Bangla script renders correctly (conjuncts/যুক্তাক্ষর, vowel signs, reph); font fallback tested at all UI sizes.
- [ ] Standard colloquial Bangla as baseline; Dhakaiya (old-Dhaka) idiom used sparingly and correctly, not as a joke.
- [ ] Regional accents (Chattogram, Sylhet, Noakhali, Rangpur, Barisal etc.) not caricatured; characters are competent and dignified.
- [ ] Code-switching reflects real use: English for office/tech words; Bangla for emotion/household words. No random English insertions.
- [ ] Terms of address correct: *Apa, Bhai, Chacha, Mama, Khala, Dada, Didi, Sir, Madam, Ustad*; avoid mis-gendering and age mismatch.
- [ ] Honorifics and formality (apni / tumi / tui) consistent with relationships; arcs show shifts intentionally.
- [ ] Profanity: mild, context-appropriate; **no slurs** targeting religion, caste, region, class, disability, gender, or ethnicity. Review list by native speakers.
- [ ] Both Bangla and English subtitles reviewed; no machine-only translation shipped.
- [ ] Numerals: choose Bangla or Western digits consistently; Bangla digits in signage where natural.
- [ ] Dates: Gregorian and Bangla calendar (Pohela Boishakh) usage consistent.

## B. Religion and festivals
- [ ] Islam (majority), Hinduism, Buddhism, Christianity and other faiths shown as normal, plural neighbours.
- [ ] Azan, Friday prayers, Ramadan iftar, Eid, Durga Puja, Saraswati Puja, Buddha Purnima, Christmas: respectful presence, accurate details, no jokes at religion's expense.
- [ ] Prayer spaces not used as combat arenas; no violence within or at religious buildings.
- [ ] No religious texts or sacred symbols as collectibles/props that can be damaged.
- [ ] Religious attire depicted as ordinary, not as a signal of villainy or virtue.
- [ ] Do not depict communal violence. Stories must not reference real communal incidents.
- [ ] Ramadan variants: reduced daytime eating in public props, iftar markets at dusk (TO VERIFY `[TV-LANG]`).
- [ ] Eid-ul-Adha animal-sacrifice content: sensitive; keep non-gratuitous, no animal harm gameplay.

## C. Food
- [ ] Authentic dishes: bhuna khichuri, tehari, kacchi, bhorta, shutki (handled respectfully), pitha, fuchka, chotpoti, jhalmuri, singara, piaju, bakarkhani, mishti doi, cha (milk tea/seven-layer fictional variant), paratha-bhaji.
- [ ] Prices and portion sizes plausible `[TV-GEO]` (no real prices committed without verification).
- [ ] No "weird food" mocking. Food is love, not a punchline.
- [ ] Halal/vegetarian context respected in vendor design.
- [ ] Real brands may be named and shown accurately (ADR-009). No defamation. Logo art needs a licence note. Fictional names remain for the antagonist's products and for any brand the team cannot clear.

## D. Class, work, gender
- [ ] Rickshaw pullers, domestic workers, garment workers, tiffin runners depicted with dignity, agency and humour.
- [ ] No poverty-porn camera lingering; slum/basti depiction uses specific, human details and non-voyeuristic framing.
- [ ] Women: diverse roles (dispatcher, RJ, clinic doctor, vendor, student). Harassment depicted only as harm, never as comedy or as player action. No "damsel" tropes.
- [ ] Children: minimal presence; no child endangerment; no child labour exploited for comedy.
- [ ] Disability and neurodiversity respectful; no slurs.
- [ ] LGBTQ+/hijra community: if depicted, with dignity, consulting community advisors `[TV-LANG]`; no jokes at expense; may be omitted if unable to do well. (Note: sensitive legal/social context.)
- [ ] Indigenous and minority communities (e.g., hill-region peoples): consult before depicting.
- [ ] Migrants and Rohingya/others: avoid stereotypes; consult before depiction.

## E. Politics, law, institutions
- [ ] No real politicians, parties, flags-as-villain markers, or real political events.
- [ ] No real government agency is depicted as corrupt. DUWW and Jol Bhaban stay fictional. Real landmark buildings may be accurate exteriors once Geo verifies them; they are not gameplay targets for destruction or scandal.
- [ ] National symbols (flag, anthem, martyr monuments, Language Movement and Liberation War memorials) treated with respect; not used as gameplay props to destroy.
- [ ] No depiction of real hartal violence, real riots, or real tragedies (e.g., factory collapses, fires) as spectacles.
- [ ] Police depiction mixed; police violence not glorified; crime shown with consequence.
- [ ] Legal review of fictional names to avoid collisions with real companies (`SNG`, `PKS`, `DUWW`, `Radio Jhilmil`). `[TV-LEGAL]`

## F. Geography and landmarks
- [ ] Real landmarks may be used by their real names after `[TV-GEO]` verification of position, distances, road names, station names, one-way systems, and building heights. Milestone 2 only places landmarks inside the 0.5 km × 0.5 km Mirpur 10 core.
- [ ] Do not misplace landmarks across neighbourhood boundaries (Mirpur 10/11 vs. Pallabi vs. Agargaon vs. Sher-e-Bangla Nagar). If a block is a composite, label it as one.
- [ ] Street signage in Bangla; transliteration choices consistent (single glossary).
- [ ] Metro line, station names and opening state per game-timeline decision (present-day vs. fictional alternate) — decision by Chief Architect/Geo Researcher.

## G. Violence and harm
- [ ] No tutorial-like depiction of real-world crimes.
- [ ] Fictional organisations only; no mimicry of real gangs or militant groups.
- [ ] Non-lethal paths for missions where plausible.
- [ ] No terrorism content; no sexual violence.
- [ ] Tragic events (floods, fires, accidents) shown with empathy; no player scoring from death.

## H. Safety content — road and kite
- [ ] Reckless driving shown with consequences; no "points for killing pedestrians".
- [ ] Kite string hazards (glass-coated *manja*) shown as a danger in a warning/tutorial context, not as a weapon to harm people.

## I. Process
| Step | Owner | When |
|------|-------|------|
| Native-speaker script review | Localization lead / consultants | Before VO recording |
| Geo verification pass | DOW Geo Researcher | Before level whitebox lock |
| Sensitivity read (religion, class, gender) | Cultural consultants | Before alpha |
| Legal name-clearance | Legal/Producer | Before reveal |
| Community playtest in Dhaka | Producer | Beta |

## J. Glossary starter (to be extended; `[TV-LANG]`)
| Term | Meaning |
|------|---------|
| Adda (আড্ডা) | Informal, long conversation among friends |
| Moholla (মহল্লা) | Neighbourhood |
| Goli (গলি) | Lane/alley |
| Jam (জ্যাম) | Traffic jam |
| Load-shedding / current-gelo | Power cut |
| IPS | Backup power unit (household) |
| Khata (খাতা) | Ledger/notebook |
| Cha (চা) | Tea |
| Tiffin (টিফিন) | Packed lunch carrier |
| Bazar (বাজার) | Market |
| Helper (হেলপার) | Bus conductor/assistant |
| Samity (সমিতি) | Association |
