# Checkpoint — 2026-06-27

State of the spectrum-lora project at end of session. Read this first tomorrow.

## Where we landed (the short version)

The original Phase-1 approach had a fundamental flaw: it paid an LLM to *guess*
band frequencies, then "validated" with a circular overlap test that passed
wrong answers (Haiku put M-LMS at 156 MHz; the check said "confirmed by 5
bands"). We stopped, diagnosed it, and pivoted to a deterministic, source-first
architecture. The eCFR corpus is now the ground-truth backbone for FCC terms.

## What is DONE and committed

- `data/structured/all_bands.json` — 1,468 bands from 9 deterministic extractors. Trusted. No LLM.
- `data/raw/ecfr/` — 17 CFR parts (Title 47), 2,497 sections, 11 MB. Legal-text
  ground truth for ~30 FCC-service terms. Pulled deterministically from eCFR API.
- `data/raw/ecfr/MANIFEST.md` — what each part defines + the eCFR coverage boundary.
- `docs/validation-design.md` — the corrected 3-tier validation architecture.
- Part 90 parse proven: §90.353 → 902-928 MHz extracts cleanly and joins to
  both the OfficialBand table (Layer 1) and the 25-110 corpus mentions (Layer 2).

## What is NOT done (tomorrow's work)

1. **Layer-3 Neo4j loader** — load CFRPart/Subpart/Section nodes with extracted
   frequencies; enrich the hollow FCCRulePart nodes. Start with Part 90 ONLY as
   a proving run, query M-LMS resolution end-to-end, THEN scale to 17 parts.
2. **Curated term→section index** (~30 entries) — maps "M-LMS" → §90.353, etc.
   Needed for the DEFINES edge. Hand-built, small.
3. **`reference_values.json`** — hand-cited constants for the ~25 terms eCFR does
   NOT cover (3GPP n5/n77, GPS L1/L2/L5, Galileo, GLONASS, eLoran). Published
   facts + citations. No LLM.
4. **Seed regeneration** — only AFTER 1-3. With ground truth in place, the LLM
   generates maybe ~5 genuinely-undefined terms (BPS, LEO PNT), not 83.
   THIS IS THE ONLY STEP THAT COSTS API MONEY. Get authorization first.

## Proposed Layer-3 graph schema (see full diagram in chat)

```
(CFRPart 90) -HAS_SUBPART-> (CFRSubpart 90-M) -HAS_SECTION-> (CFRSection 90.353
   heading, freq_low:902, freq_high:928)
        |DEFINES-> (BandTerm "M-LMS")          [BandTerm = NEW bridge node]
        |GOVERNS-> (OfficialBand "902-928")    [Layer 1, existing]
(CFRSection) <-RESOLVES_TO- (FrequencyBand "M-LMS")  [Layer 2 mentions, 25-110]
```

Value: this REPAIRS the weakest part of the existing graph — the NULL-frequency
LLM band mentions in 25-110 get an authoritative anchor. It's the in-graph fix
for the exact problem that motivated the LoRA.

## Matching architecture (decided this session — vectors are bounded)

The string-resolution problem is empirically DOMINATED by numeric ranges
("1164-1215") and vague non-band junk ("15 MHz block"), NOT semantic synonymy.
Therefore matching is tiered, deterministic-first:

```
1. Exact / normalized string match        deterministic, free
2. Curated alias table (~30 entries)       deterministic, authoritative
3. Numeric frequency-interval overlap      deterministic, precise  <- dominant case
4. Fuzzy string (RapidFuzz, threshold)     explainable, bounded
5. Vector similarity                        ONLY for prose->concept mining,
                                            ONLY to PROPOSE candidates for
                                            human/LLM confirmation,
                                            NEVER to auto-resolve into the graph
```

**Why NOT a vector DB in the resolution path:**
- Embeddings are weakest exactly where this domain is hard (acronyms/jargon).
  General embedders don't know M-LMS = Multilateration LMS.
- A vector "nearest match" is a probabilistic guess with a confidence score —
  the SAME false-confidence failure mode as the overlap-validation we killed.
- Cardinality is tiny (hundreds-thousands of strings). RapidFuzz is faster AND
  explainable ("matched Levenshtein 0.91" vs an uninterrogable cosine number).
- "1164-1215" vs "1215-1240" embed as ~similar but are adjacent NON-overlapping
  bands. Numeric interval logic gets this right; vectors get it wrong.

**Where vectors DO belong:** Phase-2 training-data MINING — finding filing prose
that discusses a band when there's no acronym/number to match (e.g. "eLoran as a
dissimilar complement to GNSS"). Qdrant infra already exists (CTV DSP, TMF).
A wrong match there costs one mediocre training pair, not corrupted ground truth.

## Hard-won lessons (so we don't repeat them)

- Re-test the premise after a model upgrade. The "needs grounding" conclusion was
  true for Haiku, FALSE for Opus. Opus zero-shot nailed M-LMS, GPS L1, ISM 5.8.
- Read live results BEFORE acting. A working Opus run was killed at entry 45 to
  add grounding that wasn't needed. The data was already correct on screen.
- Test ONE call before scaling to 83. Every expensive restart would have been
  caught by a $0.20 dry run.
- Source-first: extract from the defining authority (CFR/spec), don't guess +
  rubber-stamp. Deterministic and auditable beats probabilistic and confident.

## Repo

github.com/Eric90403/spectrum-lora (public). All above committed and pushed.
```
