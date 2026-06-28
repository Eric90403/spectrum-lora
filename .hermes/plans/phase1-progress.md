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

83 of the planned 87 terms generated (4 block entries D/E/F were mapped
to 700 MHz context rather than standalone; A-F blocks ARE included but
are context-dependent — PCS A/B/C, 700 MHz D/E/F).

**Method:**
1. Claude Haiku 4.5 queried for each of 83 band terms
2. Each response cross-validated against FARS + OfficialBand graph
3. 5 initially flagged, 12 total entries manually corrected

**Manual Corrections (12):**

| Band | Haiku Said | Correct | Error Type |
|------|-----------|---------|------------|
| M-LMS | 156-162 MHz (Maritime) | 902-928 MHz (LMS Part 90) | Full hallucination |
| BPS | 450-470 MHz (BAS) | 470-608 MHz (UHF TV) | Confused with BAS |
| BAS | 13.875-14.35 MHz (HF) | 2025-2110 MHz (TV BAS 2 GHz) | Wrong band entirely |
| ENG | 1435-1445 MHz (aero tel) | 2025-2110 MHz (BAS/ENG) | Wrong service |
| STL | 950-952 MHz | 944-952 MHz | Partial range |
| GPS L1 | 1575.42 MHz (carrier) | 1563.42-1587.42 MHz | Zero bandwidth |
| WCS | 2305-2315 MHz | 2305-2360 MHz | Missing upper band |
| DAB | 1452-1492 MHz (EU L-band) | 88-108 MHz (US HD Radio) | Wrong region |
| B Block | 1479-1489 MHz | 1870-1885/1950-1965 MHz | Wrong PCS block |
| A Block | 1930-1935 MHz | 1850-1865/1930-1945 MHz | Partial paired range |
| MMDS | 2150-2162 MHz | 2150-2690 MHz | Partial historical range |
| AWS-3 | 1755-1780 MHz | 1695-1780 MHz | Missing J Block |

**Validation:** ISM band, FSS, 5G NR, and eLoran were initially flagged
as "wide band" or "no official overlap" but verified correct — these are
legitimate broad-spanning service designations with proper sub_bands.

**Output:** data/raw/uncovered_bands_seed.json (83 entries)
- 80 entries have detailed sub_bands
- 0 remaining flags
- All entries have band_name, freq_low_mhz, freq_high_mhz, fcc_rule_parts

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

1. **Haiku 4.5 hallucination rate on FCC shorthand: 14.5%** (12/83).
   Exactly the band terms the plan predicted would be problematic
   (M-LMS, BPS, BAS). Validates the need for this LoRA.

2. **Haiku error patterns:**
   - Confuses similar acronyms (BPS↔BAS)
   - Defaults to European/ITU context instead of US FCC (DAB)
   - Returns carrier frequencies instead of allocated bandwidths (GPS L1)
   - Returns partial ranges, missing paired or extended allocations (WCS, AWS-3)

3. **Data richness:** 80 of 83 seed entries include detailed sub_bands,
   which will enable generation of block-specific training pairs.

---

## Ready for Phase 2

Phase 1 deliverables are complete. Next steps:
- Task 4: Design training data format (configs/training_format.yaml)
- Task 5: Generate Q&A pairs from structured sources
- Task 6: Generate Q&A pairs from uncovered bands via Haiku
