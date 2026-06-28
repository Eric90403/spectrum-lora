# eCFR Corpus — Title 47 (FCC Rules)

Local ingest of the 17 CFR parts that define our FCC-service band terms.
Source: eCFR Versioner API, snapshot date 2024-01-01.
Fetched deterministically (no LLM). This is **legal-text ground truth** for
FCC-service shorthand — the terms a model is least reliable on.

API pattern used:
```
https://www.ecfr.gov/api/versioner/v1/full/2024-01-01/title-47.xml?part=<N>
```

## Parts and the terms they define

| Part | Title | Sections | Defines |
|------|-------|----------|---------|
| 2  | Frequency Allocations; General Rules | 90  | Master allocation table (2.106), service defs |
| 15 | Radio Frequency Devices | 127 | ISM, U-NII, Wi-Fi, Bluetooth, Z-Wave, LoRaWAN, TVWS, 802.11ah |
| 18 | Industrial, Scientific, Medical | 22  | ISM band, ISM 2.4 GHz, ISM 5.8 GHz |
| 20 | Commercial Mobile Services | 16  | LTE/5G commercial mobile framework |
| 22 | Public Mobile Services | 153 | 800 MHz cellular |
| 24 | Personal Communications Services | 78  | PCS, PCS A-F blocks |
| 25 | Satellite Communications | 131 | MSS, FSS, BSS, DBS, SDARS, Starlink, SBAS/WAAS |
| 27 | Miscellaneous Wireless | 170 | AWS-1/3/4, WCS, BRS, EBS, 700/600/2.5 GHz/3.45 GHz, Band 14/FirstNet |
| 30 | Upper Microwave Flexible Use | 31  | mmWave 5G (n260/n261) |
| 73 | Radio Broadcast Services | 429 | AM, FM, VHF/UHF TV, ATSC 3.0, DAB |
| 74 | Auxiliary Broadcast | 149 | BAS, ENG, STL, LPTV |
| 87 | Aviation Services | 103 | GPS/GNSS aeronautical context |
| 90 | Private Land Mobile | 297 | M-LMS (90.353), 4.9 GHz public safety, DSRC/V2X |
| 95 | Personal Radio Services | 343 | RFID, some IoT |
| 96 | Citizens Broadband Radio Service | 36  | CBRS (entire part) |
| 97 | Amateur Radio Service | 64  | Amateur 2m/70cm/6m |
| 101| Fixed Microwave Services | 158 | LMDS, MMDS |

Total: 2,497 sections, 11 MB.

## What eCFR does NOT cover (verified, 0 hits)

These terms are NOT FCC rules — they come from a hand-cited constants table
(`reference_values.json`), not this corpus:

- 3GPP cellular bands (n5, n77, n78, etc.) — 3GPP TS 38.104 / 36.101
- GPS carrier frequencies (1575.42 MHz, etc.) — GPS ICD / gps.gov
- Galileo, GLONASS — GNSS ICDs
- eLoran (90-110 kHz) — ITU-R / system spec

## Genuinely undefined (human gate)

- BPS (Broadcast Positioning System) — emerging, only in FCC filings (ECFS 25-110), NAB
- LEO PNT — emerging, no canonical allocation yet

## Extraction approach

Band frequencies live in **section headings** (strongest signal) and prose.
Examples proven during ingest:
- §27.201: "WCS in the 2305-2320 MHz and 2345-2360 MHz bands"
- §90.353: "LMS operations in the 902-928 MHz band"
- §27.701: "698-746 MHz bands subject to competitive bidding"

Extractor: regex over `DIV8` headings + body text, mapped via a curated
term→section index. See `docs/validation-design.md`.
