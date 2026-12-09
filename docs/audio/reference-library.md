# Audio reference library (free / open only)

**Version:** 0.1  
**Date checked:** 4 December 2026 (Asia/Dhaka)  
**Policy:** Reference and (if later accepted into the game) ship only **CC0**, **CC BY**, or another licence that allows free use in a shipped game without a fee. Paid libraries, paid middleware, and non-commercial licences are listed only to mark them **rejected**. Every audio row is expanded in [licensing-tracker.md](licensing-tracker.md). Licences were read on the live source page, not assumed from a search snippet.

## 1. How to use this library

- **Temps / ingredients:** CC0 and CC BY recordings that are geographically close, or generic mechanical layers (rain on tin, diesel generator, jackhammer, bicycle bell). Name any wrong-region or incomplete clip with a `TEMP_` or `WRONGREGION_` prefix if it ever enters a working tree.
- **Not a finished Dhaka bed:** even the genuine Dhaka CC0 clips are short or incomplete. A field session in Mirpur 10, Mirpur 11, Pallabi, and Agargaon is still required.
- **Speech and azan:** a Creative Commons badge is not a performer release and is not a cultural clearance. Keep those rows `proposed` until review. Prefer commissioned Bangla recordings with a signed release (original work, no licence fee to a stock library).
- **Do not download or vendor binaries into git** in this research pass.

## 2. Allowed catalogues (search here first)

| Catalogue | URL | What is allowed | Caveat |
| --- | --- | --- | --- |
| Freesound | https://freesound.org/ | Individual sounds whose **page** shows CC0 or CC BY 3.0/4.0 | Many Dhaka-tagged sounds are CC BY-NC — always open the sound page. Freesound’s site itself is not a blanket licence. |
| Original field recordings + commissioned VO | (to be captured) | Preferred ship path | Requires consent/release; then register in the tracker and in `ASSET_SOURCES_AND_LICENSES.md` |

Wikimedia Commons can be searched later, but **no Commons audio row is accepted here** because no specific file was licence-checked in this pass. If a file is added later, verify the file page (not the search results) and prefer CC0 / CC BY only.

## 3. Open-source authoring and utilities (no paid tools)

These are the specified tools. Do not add paid DAWs, paid sample libraries, or paid middleware to the pipeline.

| Tool | Licence (commonly) | Role |
| --- | --- | --- |
| [Audacity](https://www.audacityteam.org/) or [Tenacity](https://tenacityaudio.org/) | GPL | Edit, clean, fade, and batch-export dry recordings |
| [Ardour](https://ardour.org/) | GPL | Multitrack editorial and session work |
| [FFmpeg](https://ffmpeg.org/) | LGPL / GPL | Convert and resample |
| [SoX](https://sox.sourceforge.net/) | LGPL | Scriptable trim, dither, simple FX |

Runtime, when an engine is accepted: **engine-native audio only** (native emitters, buses, attenuation, concurrency). If a gap remains, propose a small open-source library in a later ADR — never Wwise, FMOD, or other paid middleware.

## 4. Promising free-licensed references (verified on page)

Shortlist only. Full table: [licensing-tracker.md](licensing-tracker.md).

### 4.1 Geography-relevant (Bangladesh / Dhaka)

| Title | Author | Licence | URL | Use |
| --- | --- | --- | --- | --- |
| City traffic sound (busy traffic in Dhaka) | Balaram_Mahalder | CC0 1.0 | https://freesound.org/people/Balaram_Mahalder/sounds/715399/ | Short L0/L1 temp bed |
| Cng auto rickshaw | Balaram_Mahalder | CC0 1.0 | https://freesound.org/people/Balaram_Mahalder/sounds/723808/ | CNG temp (confirm it is local enough in listen) |
| 3Wheeler Starts | azdipu | CC0 1.0 | https://freesound.org/people/azdipu/sounds/339682/ | Start one-shot temp |
| Crows of Dhaka Kaak.wav | talatahmed | CC0 1.0 | https://freesound.org/people/talatahmed/sounds/452714/ | Evening crow colour (Savar / Dhaka area per description) |
| Urban4-Light-rain-mosque-calls.wav | urbanson4 | CC0 1.0 | https://freesound.org/people/urbanson4/sounds/319503/ | **Khulna**, not Dhaka: rain + kids + muezzin + traffic as a monsoon-layer temp only; azan still needs review |
| Azan in Bangladesh city | Balaram_Mahalder | CC0 1.0 | https://freesound.org/people/Balaram_Mahalder/sounds/723805/ | **Proposed only** — religious / possibly identifiable; do not ship without review |
| Tractor passing and night sounds | hummelks | CC BY 4.0 | https://freesound.org/people/hummelks/sounds/719386/ | Rural/highway Bangladesh night — attribution required; not a Mirpur street bed |
| Metalwork Kushtia | hummelks | CC BY 4.0 | https://freesound.org/people/hummelks/sounds/719373/ | Workshop / metal-cut colour; attribution required |
| 20200127_05h54_BURIMARI_goutte a goutte priere | DelphineWil | CC BY 4.0 | https://freesound.org/people/DelphineWil/sounds/640147/ | Burimari (not Dhaka) drip + distant prayer; attribution required; azan review still applies |

### 4.2 Generic mechanical layers (wrong or unspecified place — temp only)

| Title | Author | Licence | URL | Use |
| --- | --- | --- | --- | --- |
| Small Diesel Generator | jameswrowles | CC0 1.0 | https://freesound.org/people/jameswrowles/sounds/516759/ | Load-shedding temp |
| large diesel emergency generator is running | Garuda1982 | CC0 1.0 | https://freesound.org/people/Garuda1982/sounds/606933/ | Distant generator floor |
| Backup Generator | lakewoodsound | CC BY 4.0 | https://freesound.org/people/lakewoodsound/sounds/695776/ | Attribution required |
| dieselgenerator.wav | daroc | CC BY 4.0 | https://freesound.org/people/daroc/sounds/259912/ | Attribution required |
| rain.wav / RAINY.wav (corrugated / rain searches) | chefroe | CC0 1.0 | https://freesound.org/people/chefroe/sounds/327779/ and [327778](https://freesound.org/people/chefroe/sounds/327778/) | Rain layer temp |
| Rain On Metal Roof 5 | DrinkingWindGames | CC BY 4.0 | https://freesound.org/people/DrinkingWindGames/sounds/410930/ | Tin-roof monsoon; attribution required |
| tin roof rain.WAV | cemagar | CC BY 3.0 | https://freesound.org/people/cemagar/sounds/120352/ | Attribution required |
| Rain on tin shed roof.wav | LeviDT | CC BY 3.0 | https://freesound.org/people/LeviDT/sounds/102172/ | Attribution required |
| bicycle-bell_19.wav | newagesoup | CC0 1.0 | https://freesound.org/people/newagesoup/sounds/383631/ | Placeholder bell (not a Dhaka rickshaw bell) |
| Bell Ring | qubodup | CC0 1.0 | https://freesound.org/people/qubodup/sounds/168709/ | Placeholder bell |
| road construction work with jackhammer | Garuda1982 | CC0 1.0 | https://freesound.org/people/Garuda1982/sounds/685917/ | Construction temp |
| Thailand Bangkok heavy city roar and construction jackhammer… | kyles | CC0 1.0 | https://freesound.org/people/kyles/sounds/177537/ | Wrong city — texture temp only |

### 4.3 Free-licensed but wrong region (timbre study only)

| Title | Author | Licence | URL | Why not ship as Dhaka |
| --- | --- | --- | --- | --- |
| INSIDE AN AUTO RICKSHAW IN MUMBAI.mp3 | ambar das | CC0 1.0 | https://freesound.org/people/ambar%20das/sounds/203177/ | Mumbai cabin |
| auto-rickshaw-Chennai-2.wav | xserra | CC BY 4.0 | https://freesound.org/people/xserra/sounds/179591/ | Chennai, attribution required |
| Rickshaw bells in China | iainmccurdy | CC BY 4.0 | https://freesound.org/people/iainmccurdy/sounds/571361/ | China |
| Rickshaw@FreeSchoolStreet… | Calcuttan | CC BY 4.0 | https://freesound.org/people/Calcuttan/sounds/245287/ | Kolkata |
| istanbul adhan.wav | volivieri | CC BY 4.0 | https://freesound.org/people/volivieri/sounds/161185/ | Wrong recitation / city; also religious review |
| Call to Prayer, Old Dehli.wav | RTB45 | CC BY 4.0 | https://freesound.org/people/RTB45/sounds/185172/ | Delhi |
| Morning call to prayer on Bodufolhudhoo, Maldives | jrosin | CC BY 4.0 | https://freesound.org/people/jrosin/sounds/861625/ | Maldives |
| Early Morning Azan … Mt. Merapi | SDLx | CC BY 3.0 | https://freesound.org/people/SDLx/sounds/260102/ | Indonesia |
| Call to Prayer | 3bagbrew | CC0 1.0 | https://freesound.org/people/3bagbrew/sounds/144431/ | Unspecified place; religious review |
| Kampala market / vendor street (kyles 407155) | kyles | CC0 1.0 | https://freesound.org/people/kyles/sounds/407155/ | Wrong language (not Bangla) — **do not use as vendor bed** |

## 5. Rejected catalogues and files (do not use)

| Source | Why rejected | URL | Licence as verified |
| --- | --- | --- | --- |
| Dhaka Street Sound-Binaural (azdipu, 18:26) | Best Dhaka street bed found, but **CC BY-NC 4.0** | https://freesound.org/people/azdipu/sounds/843558/ | CC BY-NC 4.0 — commercial use not allowed |
| Other Freesound BY-NC (examples checked: hummelks 719387, 719381; xavierbonfill 240455) | Non-commercial | see tracker | CC BY-NC 4.0 |
| Cargos & ferries horns & sirens #3; Ferry engine with horn (arnaud coutancier) | Ferry temps would have been useful; **BY-NC** | https://freesound.org/people/arnaud%20coutancier/sounds/514227/ and [435875](https://freesound.org/people/arnaud%20coutancier/sounds/435875/) | CC BY-NC 3.0 |
| BBC Sound Effects (RemArc) | Public terms: non-commercial, personal, or formal education only; commercial use requires a paid licence from Pro Sound Effects (per [licensing page](https://sound-effects.bbcrewind.co.uk/licensing), checked 4 Dec 2026) | https://sound-effects.bbcrewind.co.uk/licensing | Not free for a shipped game under this project’s policy |
| Epidemic Sound (incl. a titled Dhaka rickshaw/horn bed) | Paid subscription library | https://www.epidemicsound.com/sound-effects/tracks/98f43908-5cbf-48e9-b0ef-47ce7fc42bc5/ | Paid — rejected |
| Any Wwise / FMOD commercial pack, Sonniss paid packs, or unverified “royalty-free” marketplace file | Paid or unchecked | — | Rejected / UNVERIFIED |
| YouTube / social scrapes of vendors, buses, or azan | No reliable licence or release | — | UNVERIFIED - do not use |

## 6. Capture gaps (original recordings needed)

Priority for the opening area (Mirpur 10 / 11, Pallabi, Agargaon):

1. Corridor and residential-lane beds at morning peak, midday, fajr, and late night (dry, then rain).
2. Pedal-rickshaw bells and pass-bys; e-rickshaw horns in lanes; CNG exterior starts, idles, and pass-bys.
3. Local bus pass-bys plus **dry VO** for helpers (destination chants for the four places).
4. Neighbourhood hawker cries and a *kacha bazar* walla in Bangladeshi Bangla.
5. Azan from local loudspeakers, commissioned or released, with review.
6. Diesel generators in alleys / apartment blocks; construction (including night IR events).
7. Rain on local tin roofs, wet tarmac, and flooded lane wading.

Sadarghat / launch horns and Old Dhaka alleys are a later capture set (Milestone 5).
