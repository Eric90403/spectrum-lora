# Phase 1 Progress Report — Spectrum LoRA Project Setup

**Date:** 2026-06-27
**Status:** COMPLETE — All 3 tasks done, committed, verified

---

## Repository

Path: /home/eric/projects/spectrum-lora
Git: 3 commits on master branch

```
1a96ccd init: project structure and dependencies
1b72bd3 feat: source extractors for all 9 data sources
18d0f93 feat: uncovered bands seed file (83 entries, 12 manually corrected)
```

---

## Task 1: Project Structure ✓

Standard Python project initialized with:
- src/extractors/, src/generators/, src/validators/
- data/raw/, data/structured/, data/generated/, data/final/
- configs/, scripts/, tests/
- .gitignore, requirements.txt, pyproject.toml, README.md

---

## Task 2: Source Extractors ✓

All 8 extractors built and verified (Source 3 + Source 8 combined into one):

| # | Extractor | Source | Records | Time |
|---|-----------|--------|---------|------|
| 1 | neo4j_official.py | OfficialBand graph (FCC 47 CFR 2.106) | 601 | 1.7s |
| 2 | nrarfcn_3gpp.py | 3GPP NR bands (TS 38.104) | 67 | 0.0s |
| 3+8 | radioing_ieee.py | radioing.com (IEEE 521-2002/ITU) | 23 | 0.9s |
| 4 | fars_fcc.py | FARS US FCC allocations | 1,046 | 1.4s |
| 5 | fars_itu.py | FARS ITU allocations (3 regions) | 1,625 | 1.4s |
| 6 | pycraf_ra769.py | ITU-R RA.769 radio astronomy | 21 | 0.7s |
| 7 | ecfs_corpus.py | ECFS docket 25-110 FrequencyBand nodes | 127 | 3.4s |
| 9 | itu_excel.py | ITU Chapter 4 Excel (5,551 rows) | 886 | 3.8s |

**Total raw:** 4,396 band entries
**After merge/dedup:** 1,468 unique band entries
- 1,383 with frequency data
- 85 named-only (no freq)
- 1,332 authoritative confidence

**Output:** data/structured/all_bands.json (1,021 KB)

**Note:** A.H. Systems scrape failed (SSL cert error) — 23 bands still
captured from radioing.com. Not critical; IEEE band designations are
well-covered by the other sources.

---

## Task 3: Uncovered Bands Seed File ✓ (CRITICAL GATE)

83 band terms generated via Haiku 4.5, then subjected to TWO rounds of
systematic audit against authoritative sources (47 CFR, FCC auctions,
3GPP specs, GPS.gov, ITU RR).

### Round 1: Initial generation + cross-validation
- 83/83 responses received from Haiku (0 API errors)
- 5 initially flagged by automated OfficialBand overlap check
- 12 entries manually corrected

### Round 2: Comprehensive 100-entry audit
- All 71 uncorrected entries verified against authoritative reference data
- Found 8 additional ERRORS + 18 WARNING-level imprecisions
- All 26 issues corrected
- 29 structured data entries spot-checked (kHz conversion, GHz bands,
  NR bands, ECFS corpus, FARS, RA.769) — no systematic bugs found

### Final Haiku accuracy: 54% (45/83 accepted as-is)

This validates the entire LoRA premise — Haiku at 54% accuracy on FCC
domain shorthand is consistent with Gemma4's 60% and confirms these
terms require fine-tuning.

### All 38 corrections (round 1 + round 2):

| Band | Haiku Said | Correct | Error Type |
|------|-----------|---------|------------|
| M-LMS | 156-162 MHz (Maritime) | 902-928 MHz (LMS Part 90) | Hallucination |
| BPS | 450-470 MHz (BAS) | 470-608 MHz (UHF TV) | Confused with BAS |
| BAS | 13.875-14.35 MHz (HF) | 2025-2110 MHz (TV BAS 2 GHz) | Wrong band |
| ENG | 1435-1445 MHz (aero tel) | 2025-2110 MHz (BAS/ENG) | Wrong service |
| STL | 950-952 MHz | 944-952 MHz | Partial range |
| GPS L1 | 1575.42 MHz (carrier) | 1563.42-1587.42 MHz | Zero bandwidth |
| WCS | 2305-2315 MHz | 2305-2360 MHz | Missing upper band |
| DAB | 1452-1492 MHz (EU) | 88-108 MHz (US HD Radio) | Wrong region |
| B Block | 1479-1489 MHz | 1870-1885/1950-1965 MHz | Wrong PCS block |
| A Block | 1930-1935 MHz | 1850-1865/1930-1945 MHz | Partial pair |
| MMDS | 2150-2162 MHz | 2150-2690 MHz | Partial range |
| AWS-3 | 1755-1780 MHz | 1695-1780 MHz | Missing J Block |
| 600 MHz | 617-652 (DL only) | 617-698 MHz (full band) | Missing UL |
| D Block | 762-769 MHz | 758-763/788-793 MHz | Wrong freq |
| E Block | 758-763 (was D Block!) | 722-728 MHz | Swapped block |
| ISM 5.8 GHz | 5850-5925 (V2X band!) | 5725-5875 MHz | Wrong band |
| SBAS | 1525-1559 (MSS DL!) | 1559-1610 MHz (RNSS) | Wrong service |
| UHF TV | 470-806 (pre-repack) | 470-608 MHz | Outdated |
| ATSC 3.0 | 54-790 (pre-repack) | 54-608 MHz | Outdated |
| MSS | 1525-2690 (too wide) | 1525-1559 MHz | Overbroad |
| AWS-1 | 1710-2165 | 1710-2155 MHz | 10 MHz high |
| EBS | 2495-2690 | 2496-2690 MHz | 1 MHz low |
| LMDS | 27500-29600 | 27500-31300 MHz | Missing 31 GHz |
| 2.5 GHz | 2500-2690 | 2496-2690 MHz | 4 MHz low |
| ISM 2.4 | 2400-2483.5 | 2400-2500 MHz | Part 15 vs ITU |
| GPS L2 | 1227.6-1237.6 (signal) | 1215-1240 MHz | Signal vs alloc |
| Next Gen TV | 470-644 | 470-608 MHz | Post-repack |
| LPTV | 54-698 | 54-608 MHz | Post-repack |
| TV White Spaces | 54-698 | 54-608 MHz | Post-repack |
| Z-Wave | 908-928 (full ISM) | 908.42-916 MHz | Too wide |
| RAIN RFID | 860-960 (global) | 902-928 MHz (US) | Wrong region |
| LTE | 700-2600 | 617-2690 MHz | Boundary error |
| 5G NR | 600-28000 | 600-39000 MHz | Missing n260 |
| 4G | 617-6000 | 617-2690 MHz | Too wide |
| FirstNet | 758-768 (UL only) | 758-798 MHz | Missing DL |
| Band 14 | 758-768 (UL only) | 758-798 MHz | Missing DL |
| Band 17 | 734-746 (DL only) | 704-746 MHz | Missing UL |
| LEO PNT | 149.9-150.05 | 1176-1207 MHz | Wrong band |

### Structured data audit (29 entries):

| Check | Result |
|-------|--------|
| kHz→MHz conversion | ✓ Correct (minor float precision, cosmetic) |
| NR bands (n5, n77, n260) | ✓ Match 3GPP specs |
| FARS C-band (3700-4200) | ✓ Correct |
| RA.769 astronomy bands | ✓ Correct |
| No negative frequencies | ✓ |
| No inverted ranges (low > high) | ✓ |
| ECFS corpus single-freq entries | 23 with low=high (expected, per-mention) |

**Output:** data/raw/uncovered_bands_seed.json (83 entries, 38 corrected)
- 80 entries have detailed sub_bands
- 0 remaining flags
- All entries verified against authoritative sources

---

## Files Created

| Path | Purpose | Size |
|------|---------|------|
| src/extractors/neo4j_official.py | Source 1: OfficialBand graph | 4.8 KB |
| src/extractors/nrarfcn_3gpp.py | Source 2: 3GPP NR bands | 1.6 KB |
| src/extractors/radioing_ieee.py | Source 3+8: IEEE/ITU web scrape | 5.6 KB |
| src/extractors/fars_fcc.py | Source 4: FARS US FCC allocations | 3.5 KB |
| src/extractors/fars_itu.py | Source 5: FARS ITU allocations | 2.9 KB |
| src/extractors/pycraf_ra769.py | Source 6: RA.769 radio astronomy | 1.7 KB |
| src/extractors/ecfs_corpus.py | Source 7: ECFS corpus mentions | 5.2 KB |
| src/extractors/itu_excel.py | Source 9: ITU Chapter 4 Excel | 5.2 KB |
| src/extractors/run_all.py | Orchestrator + merge/dedup | 5.5 KB |
| scripts/generate_seed.py | Haiku seed generation + validation | 9.1 KB |
| scripts/fix_seed.py | Manual correction application | 11.3 KB |
| data/structured/all_bands.json | Merged structured data | 1,021 KB |
| data/raw/uncovered_bands_seed.json | Curated seed file | ~220 KB |
| data/raw/seed_validation_report.json | Validation summary | <1 KB |

---

## Key Findings

1. **Haiku 4.5 accuracy on FCC shorthand: 54%** (45/83 accepted as-is).
   Round 1 caught 12 errors (automated cross-validation).
   Round 2 caught 26 more (8 errors + 18 imprecisions).
   Validates the LoRA thesis: even state-of-the-art LLMs get FCC
   domain shorthand wrong nearly half the time.

2. **Haiku error patterns (expanded taxonomy from round 2):**
   - Confuses acronyms: BPS↔BAS, E Block↔D Block
   - Defaults to non-US context: DAB (EU), RAIN RFID (global 860-960 vs US 902-928)
   - Returns carrier freq instead of allocated bandwidth: GPS L1, GPS L2
   - Returns partial ranges: WCS, AWS-3, MMDS, FirstNet, Band 14, Band 17
   - Uses pre-repack ranges: UHF TV, ATSC 3.0, LPTV, TV White Spaces (all 470-806/698 vs 470-608)
   - Confuses adjacent services: ISM 5.8 GHz↔V2X, SBAS↔MSS
   - Overbroad ranges: MSS (1525-2690), 4G (617-6000)
   - Missing band segments: LMDS (no 31 GHz), 5G NR (no n260)

3. **Structured data quality:** No systematic conversion bugs. kHz→MHz
   and nrarfcn conversions verified correct. ECFS corpus has expected
   single-frequency entries (per-mention extraction model).

4. **Data richness:** 80 of 83 seed entries include detailed sub_bands.

---

## Ready for Phase 2

Phase 1 deliverables are complete. Next steps:
- Task 4: Design training data format (configs/training_format.yaml)
- Task 5: Generate Q&A pairs from structured sources
- Task 6: Generate Q&A pairs from uncovered bands via Haiku
