# Validation Design — Corrected

## The flaw in the original process

The original seed validation checked each LLM-proposed frequency against
`all_bands.json` with an **overlap test**: "does this frequency range overlap
any band in the FCC allocation table?"

This is **circular and nearly useless** for the terms that matter:

1. The allocation table is organized by **frequency + formal service name**.
   It never contains FCC shorthand strings like "M-LMS", "CBRS", or "BPS".
2. The table is densely populated from 8.3 kHz to 275 GHz with almost no gaps.
   *Almost any* plausible frequency overlaps *something*.
3. Proof: Haiku placed M-LMS at 156–162 MHz (wrong; that's VHF maritime).
   The overlap check reported **"Confirmed by 5 official bands."** It passed a
   wrong answer, because 156–162 MHz also has allocations.

The overlap test proves *"spectrum is allocated here,"* not *"this term lives here."*
Those are different claims. The first is nearly always true and tells us nothing.

## The correct principle

> Validate each term against the source that **defines** it — not against a
> generic allocation table.

The defining authority differs by term type. Critically, for the FCC-specific
shorthand (the terms the LLM is worst at), the defining authority is the
**actual CFR rule part**, which is machine-readable and free via the eCFR API.

## Authority map (which source validates which term)

| Term category | Examples | Authoritative source | Machine-readable? |
|---|---|---|---|
| FCC service / auction shorthand | M-LMS, CBRS, BRS, EBS, MMDS, LMDS, AWS-1/3/4, WCS, PCS, 700/600/800 MHz, Part 15 | **eCFR** (47 CFR Parts 27/90/96/24/...) | YES — eCFR API |
| 3GPP cellular bands | n5, n77, n78, Band 14, Band 17, LTE, 5G NR | 3GPP TS 38.104 / 36.101 (via `nrarfcn`) | YES — have it |
| GNSS / navigation | GPS L1/L2/L5, Galileo E1/E5, GLONASS, RNSS, WAAS, SBAS | GPS ICD (gps.gov), ITU RR Article 5 RNSS | YES — published constants |
| Unlicensed / IoT standards | Wi-Fi 6E, U-NII, Bluetooth, NFC, Z-Wave, LoRaWAN, 802.11ah | IEEE 802.11 / Bluetooth SIG / FCC Part 15 | YES — published constants |
| Broadcast | AM, FM, VHF/UHF TV, ATSC 3.0, LPTV, TVWS | 47 CFR Part 73/74 + post-repack channel plan | YES — eCFR + known plan |
| Terrestrial PNT (emerging) | eLoran | ITU-R / system spec (90–110 kHz, internationally standardized) | YES — published constant |
| Genuinely undefined yet | BPS, LEO PNT | FCC filings (your ECFS docket 25-110), NAB, NextNav petitions | NO — **human gate required** |

## Validation tiers

**Tier 1 — Deterministic, free, scriptable (eCFR):**
For FCC-service terms, query the eCFR API for the rule part and confirm the
proposed frequency range appears in the defining text. Example: M-LMS → fetch
47 CFR 90.353 → confirm "902–928 MHz" present. This is the legal definition,
not an overlap heuristic.

**Tier 2 — Hand-cited stable constants:**
For 3GPP / GNSS / IEEE terms, the authoritative values are fixed published
facts. Record them in `reference_values.json` with the citation. No lookup
needed — these don't change. (3GPP n5 = 869–894 MHz DL, GPS L1 = 1575.42 MHz
center / 1563.42–1587.42 allocated, etc.)

**Tier 3 — Human gate:**
For terms with no machine-readable defining source (BPS, LEO PNT), a human
confirms against current FCC filings. These are flagged explicitly as
"expert-reviewed, no canonical spec exists yet" — honest labeling instead of
false "validated."

## What changes in the pipeline

- The overlap check is **demoted** to a sanity floor only (catches absurd
  values like negative or >300 GHz), and clearly labeled as such. It is NEVER
  reported as "confirmed."
- A new field per seed entry: `validation_authority` (e.g. "47 CFR 90.353",
  "3GPP TS 38.104 Table 5.2-1", "gps.gov L1 ICD", "human review — ECFS 25-110").
- A new field: `validation_status` ∈ {confirmed_by_spec, expert_reviewed, unverified}.
- No entry ships as "validated" unless it traces to a real defining source.

## Cost

- Tier 1 (eCFR): free, no API key, deterministic. ~30 terms.
- Tier 2 (constants): free, no calls. ~48 terms.
- Tier 3 (human): your time, ~5 terms.
- LLM generation cost is unchanged and separate; this design only governs how
  generated values are *checked*.
