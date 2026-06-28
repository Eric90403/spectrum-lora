# Spectrum Domain LoRA Training Data Generation & Fine-Tuning Plan

> **For Hermes:** Use subagent-driven-development skill to implement this plan task-by-task. This plan is self-contained — the implementer has never seen the current session. All context is included.

**Goal:** Generate a high-quality QLoRA training dataset that teaches Gemma 4 31B to resolve radio frequency spectrum band shorthand (e.g., "M-LMS" → 902-928 MHz, "eLoran" → 90-110 kHz) to canonical frequency allocations, then fine-tune the model using that dataset.

**Architecture:** A Python pipeline that (1) extracts structured band data from 9 curated sources, (2) generates Q&A training pairs using Claude Haiku 4.5 as the data generation LLM, (3) validates generated pairs against authoritative sources, (4) exports to HuggingFace datasets format, and (5) fine-tunes Gemma 4 31B-IT using QLoRA via HuggingFace TRL + PEFT + bitsandbytes (per Google's official guide).

**Tech Stack:**
- Python 3.14 (system Python on Ubuntu 26.04)
- Anthropic Claude Haiku 4.5 (`claude-haiku-4-5-20251001`) via API for training data generation
- HuggingFace Transformers 5.11+, TRL, PEFT, bitsandbytes, datasets for fine-tuning
- Neo4j (ecfs-neo4j container) for OfficialBand graph data
- `nrarfcn` Python package for 3GPP band data
- openpyxl for ITU Chapter 4 Excel parsing
- RTX Pro 5000 72GB Blackwell (sm_120, CUDA 13.0) for QLoRA training

**Repository:** `/home/eric/projects/spectrum-lora`

---

## Background & Context

### Why This LoRA Exists

Eric Stewart (EVP Strategy, Entravision) is building a Neo4j knowledge graph of FCC regulatory filings (the "ECFS graph"). The graph extraction pipeline uses Gemma 4 31B via vLLM to extract frequency band references from filings. The model fails on FCC-specific shorthand:

- **M-LMS** → Gemma4 hallucinated "Medium-frequency Low-power Maritime Signaling" (correct: Multilateration Location and Monitoring Service, 902-928 MHz)
- **eLoran** → Gemma4 said 100-110 MHz (correct: 100-110 kHz = 0.09-0.11 MHz)
- **BPS** → Gemma4 returned null (correct: Broadcast Positioning System, operates in UHF TV spectrum 470-608 MHz)

A LoRA fine-tune on spectrum domain knowledge will teach Gemma4 these mappings natively, eliminating the need for prompt-injection workarounds.

### The 9 Curated Data Sources

All sources are already on disk or accessible. No additional downloads needed except the base model for fine-tuning.

| # | Source | Location | Format | Records | Covers |
|---|---|---|---|---|---|
| 1 | ECFS OfficialBand graph | Neo4j ecfs-neo4j (`bolt://localhost:7689`, auth: `neo4j/ecfsgraph2026`) | Cypher query | 730 bands, 176 services, 29 rule parts, 922 footnotes | FCC 47 CFR 2.106 |
| 2 | `nrarfcn` Python package | `pip install nrarfcn` (already installed) | Python API | 67 NR + LTE bands | 3GPP TS 38.104/36.104 |
| 3 | radioing.com eEngineer | `https://www.radioing.com/eengineer/bands.html` | HTML (scrape at build time) | ~45 entries | IEEE 521-2002 + ITU + military band designations |
| 4 | FARS US FCC allocations | `/tmp/usfcc_allocations.js` (downloaded) | JS/JSON array | 1,046 entries | Full FCC table with US footnotes |
| 5 | FARS ITU allocations | `/tmp/itu_allocations.js` (downloaded) | JS/JSON array | ~1,500 entries | All 3 ITU regions |
| 6 | pycraf RA.769 | `from pycraf import protection` (installed) | Python API | 21 bands | ITU-R radio astronomy protection |
| 7 | ECFS corpus mentions | Neo4j ecfs-neo4j | Cypher query | 615 FrequencyBand nodes for docket 25-110 | FCC regulatory shorthand in filing context |
| 8 | A.H. Systems / radioing.com | `https://www.ahsystems.com/resources/application-notes/frequency-band-designations` | HTML (scrape) | ~45 entries | IEEE/ITU + common bands (GPS, RFID, GSM, Wi-Fi) |
| 9 | ITU Chapter 4 Excel | `/home/eric/Downloads/4_2021_edition_rev_2023.xlsx` | Excel (openpyxl) | 5,563 rows, 123 cols | Canonical ITU+US table with FCC Rule Part column |

### The 87 Uncovered Band Terms

These terms have no structured source and require LLM-assisted data generation with validation:

**FCC Auction/Commercial:** AWS-1, AWS-3, AWS-4, PCS, WCS, BRS, EBS, MMDS, LMDS, CBRS, 700 MHz, 600 MHz, 800 MHz, 2.5 GHz, 3.5 GHz, 3.45 GHz, A/B/C/D/E/F Blocks

**FCC Services:** M-LMS, ISM band, ISM 2.4 GHz, ISM 5.8 GHz

**Navigation/PNT:** GPS L1/L2/L5, GLONASS, Galileo E1/E5, eLoran, RNSS, WAAS, SBAS

**Broadcast:** AM/FM broadcast, UHF/VHF TV, ATSC 3.0, BPS, Next Gen TV, LPTV, TV White Spaces

**Satellite:** MSS, FSS, BSS, DBS, SDARS, Sirius XM, LEO PNT, Starlink

**IoT/Unlicensed:** Wi-Fi HaLow, 802.11ah, Z-Wave, LoRaWAN, Wi-SUN FAN, RFID, RAIN RFID, UHF RFID, NFC, Bluetooth, Wi-Fi 6E, U-NII

**Cellular:** LTE, 5G NR, 4G, FirstNet, Band 14, Band 17

**Safety:** V2X, DSRC, C-V2X, 4.9 GHz public safety

**Specialized:** STL, BAS, ENG, DARS, DAB, Amateur 2m/70cm/6m

### Hardware & Credentials

| Resource | Value |
|---|---|
| GPU | NVIDIA RTX PRO 5000 72GB Blackwell (sm_120, CUDA 13.0) |
| PyTorch | 2.12.0+cu130 |
| Transformers | 5.11.0 (already installed) |
| Anthropic API key | `pass show pi/anthropic` (ANTHROPIC_API_KEY env var) |
| Anthropic model | `claude-haiku-4-5-20251001` |
| HuggingFace | `pass show pi/huggingface` for model access (Gemma 4 requires agreement) |
| Base model for fine-tune | `google/gemma-4-31B-IT` (NOT the NVFP4 variant — QLoRA quantizes at load) |
| Production model | `nvidia/Gemma-4-31B-IT-NVFP4` (served via vLLM on port 8765) |
| Disk | 507 GB free on /home |
| Neo4j | `sudo docker exec ecfs-neo4j cypher-shell -u neo4j -p ecfsgraph2026` |

### Google's Official QLoRA Recipe (from the guide)

```python
# Key settings from https://ai.google.dev/gemma/docs/core/huggingface_text_finetune_qlora
model_id = "google/gemma-4-31B-IT"  # or "google/gemma-4-E2B" for smaller
quantization_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_compute_dtype=torch.bfloat16,
    bnb_4bit_use_double_quant=True,
)
peft_config = LoraConfig(
    lora_alpha=8,
    lora_dropout=0.05,
    r=16,
    bias="none",
    target_modules="all-linear",
    task_type="CAUSAL_LM",
)
training_args = SFTConfig(
    output_dir="./results",
    num_train_epochs=3,
    per_device_train_batch_size=1,
    gradient_accumulation_steps=8,
    learning_rate=1e-4,
    warmup_ratio=0.1,
    lr_scheduler_type="cosine",
    bf16=True,
    logging_steps=5,
    eval_strategy="epoch",
    save_strategy="epoch",
    max_seq_length=1024,
    packing=True,
)
# Dataset format: {"messages": [{"role": "system", ...}, {"role": "user", ...}, {"role": "assistant", ...}]}
```

---

## Step-by-Step Plan

### Phase 1: Project Setup (Tasks 1-3)

#### Task 1: Create Git Repository

**Objective:** Initialize the spectrum-lora project with proper structure.

**Files:**
- Create: `/home/eric/projects/spectrum-lora/`
- Create: `/home/eric/projects/spectrum-lora/README.md`
- Create: `/home/eric/projects/spectrum-lora/.gitignore`
- Create: `/home/eric/projects/spectrum-lora/requirements.txt`
- Create: `/home/eric/projects/spectrum-lora/pyproject.toml`

**Step 1: Create directory and initialize git**

```bash
mkdir -p /home/eric/projects/spectrum-lora
cd /home/eric/projects/spectrum-lora
git init
```

**Step 2: Create .gitignore**

```
__pycache__/
*.pyc
.env
*.egg-info/
dist/
build/
results/
checkpoints/
wandb/
*.safetensors
*.bin
*.pt
raw_sources/
data/generated/
.venv/
```

**Step 3: Create requirements.txt**

```
# Data generation
anthropic>=0.49.0
openpyxl>=3.1.0
nrarfcn>=2.6.0
neo4j>=5.0.0
pycraf>=2.1.0
requests>=2.31.0
beautifulsoup4>=4.12.0

# Dataset
datasets>=3.0.0
jsonlines>=4.0.0

# Fine-tuning (install separately — heavy deps)
# torch>=2.12.0
# transformers>=5.10.1
# trl>=0.17.0
# peft>=0.19.0
# bitsandbytes>=0.45.0
# accelerate>=1.5.0
# flash-attn  # optional, for Ampere+
```

**Step 4: Create directory structure**

```bash
mkdir -p src/{extractors,generators,validators}
mkdir -p data/{raw,structured,generated,final}
mkdir -p configs
mkdir -p scripts
mkdir -p tests
touch src/__init__.py src/extractors/__init__.py src/generators/__init__.py src/validators/__init__.py
```

**Step 5: Create README.md**

```markdown
# spectrum-lora

QLoRA training dataset and fine-tuning pipeline for teaching Gemma 4 31B
to resolve radio frequency spectrum band shorthand to canonical frequency
allocations.

## Sources
- FCC Table of Frequency Allocations (47 CFR 2.106) via Neo4j
- 3GPP NR/LTE band definitions via nrarfcn
- ITU Chapter 4 Table of Frequency Allocations (Excel)
- IEEE GRSS FARS database (US FCC + ITU allocations)
- IEEE 521-2002 radar band designations
- ITU-R RA.769 radio astronomy protection bands
- ECFS regulatory filing corpus (docket 25-110)
- FCC regulatory shorthand (LLM-generated with validation)

## Pipeline
1. `python -m src.extractors.run_all` — Extract structured data from all 9 sources
2. `python -m src.generators.generate_training_data` — Generate Q&A pairs via Haiku 4.5
3. `python -m src.validators.validate` — Validate against authoritative sources
4. `python scripts/train_qlora.py` — Fine-tune Gemma 4 31B-IT with QLoRA
5. `python scripts/evaluate.py` — Test the fine-tuned model
```

**Step 6: Commit**

```bash
git add -A
git commit -m "init: project structure and dependencies"
```

---

#### Task 2: Build Source Extractors

**Objective:** Write Python modules that extract structured band data from each of the 9 sources into a common intermediate JSON format.

**Common output schema** (each extractor produces a list of these):

```json
{
  "band_name": "M-LMS",
  "aliases": ["Multilateration Location and Monitoring Service", "Location and Monitoring Service"],
  "freq_low_mhz": 902.0,
  "freq_high_mhz": 928.0,
  "freq_unit": "MHz",
  "allocation_type": "non-federal",
  "services": ["Location and Monitoring Service"],
  "fcc_rule_parts": ["90"],
  "itu_region": 2,
  "footnotes": ["US18"],
  "source": "neo4j_official_band",
  "source_authority": "FCC 47 CFR 2.106",
  "context_notes": "Licensed M-LMS spectrum in the Lower 900 MHz band",
  "confidence": "authoritative"
}
```

**Files to create (one per source):**

- `src/extractors/neo4j_official.py` — Source 1: Query OfficialBand→AllocationService→FCCRulePart
- `src/extractors/nrarfcn_3gpp.py` — Source 2: All NR and LTE bands via nrarfcn API
- `src/extractors/radioing_ieee.py` — Source 3+8: Scrape radioing.com + A.H. Systems
- `src/extractors/fars_fcc.py` — Source 4: Parse `/tmp/usfcc_allocations.js`
- `src/extractors/fars_itu.py` — Source 5: Parse `/tmp/itu_allocations.js`
- `src/extractors/pycraf_ra769.py` — Source 6: pycraf protection.ra769_limits()
- `src/extractors/ecfs_corpus.py` — Source 7: Query FrequencyBand nodes + evidence text
- `src/extractors/itu_excel.py` — Source 9: Parse `/home/eric/Downloads/4_2021_edition_rev_2023.xlsx`
- `src/extractors/run_all.py` — Orchestrator that runs all extractors and merges output

**Key implementation details:**

For `neo4j_official.py`:
```python
# Connection: bolt://localhost:7689, neo4j/ecfsgraph2026
# Query: MATCH (ob:OfficialBand)-[:ALLOCATED_TO]->(svc:AllocationService)
#         OPTIONAL MATCH (ob)-[:GOVERNED_BY]->(rp:FCCRulePart)
#         OPTIONAL MATCH (ob)-[:REFERENCES]->(fn:Footnote)
#         RETURN ob.range_text, ob.freq_low_mhz, ob.freq_high_mhz,
#                ob.federal_allocation, ob.non_federal_allocation,
#                collect(DISTINCT svc.name), collect(DISTINCT rp.part_number),
#                collect(DISTINCT fn.code)
```

For `nrarfcn_3gpp.py`:
```python
import nrarfcn as nr
# Iterate band numbers 1-104, 255-263
# nr.get_frequency_range(f'n{i}') returns (dl_low, dl_high) in MHz
# nr.get_duplex_mode(f'n{i}') returns 'FDD', 'TDD', or 'SDL'
```

For `fars_fcc.py`:
```python
# File: /tmp/usfcc_allocations.js
# Parse: split on 'usfcc_allocations=', take second array, json.loads
# Schema: {"region": "4"|"5", "khzmin": "...", "khzmax": "...",
#           "primaryuse": "...", "secondaryuse": "...", "footnotes": "<HTML>"}
# Region 4 = Federal, Region 5 = Non-Federal
# Convert khz to MHz: float(khzmin) / 1000
# Strip HTML from footnotes: use BeautifulSoup
```

For `itu_excel.py`:
```python
# File: /home/eric/Downloads/4_2021_edition_rev_2023.xlsx
# Sheet: 'Table 1', 5563 rows × 123 columns
# Column layout:
#   Col A (idx 0):   Region 1 (International)
#   Col R (idx 17):  Region 2 (International)
#   Col AI (idx 34): Region 3 (International)
#   Col BC (idx 54): Federal Table (US)
#   Col CD (idx 81): Non-Federal Table (US)
#   Col DB (idx 105): FCC Rule Part(s)
# Data starts at row 13
# Cell format: "freq_low-freq_high\nSERVICE1\nSERVICE2\nfootnote1 footnote2"
# Freq values are in kHz for the ITU table (convert to MHz)
# Parse FCC Rule Parts: regex r'\((\d+[A-Z]?)\)' from col 106
```

For `ecfs_corpus.py`:
```python
# Query the FrequencyBand nodes WITH their source evidence text
# MATCH (fb:FrequencyBand)<-[:MENTIONS_BAND]-(e)<-[:ASSERTS|HAS_QUOTE|MAKES]-(f:Filing {docket: '25-110'})
# RETURN fb.name, fb.freq_low_mhz, fb.freq_high_mhz, fb.aliases, fb.descriptors,
#        COALESCE(e.claim_text, e.text, e.extracted_quote) AS evidence_text
# This gives us regulatory shorthand IN CONTEXT — essential for training data
```

**Merge logic in `run_all.py`:**
- Deduplicate by (freq_low_mhz, freq_high_mhz) within 1% tolerance
- Prefer authoritative sources (ITU Excel > FARS > Neo4j > scrape)
- Merge aliases across sources
- Write to `data/structured/all_bands.json`

**Step: Run and verify**

```bash
cd /home/eric/projects/spectrum-lora
python -m src.extractors.run_all
# Expected: data/structured/all_bands.json with ~800-1200 unique band entries
```

**Commit:**
```bash
git add -A && git commit -m "feat: source extractors for all 9 data sources"
```

---

#### Task 3: Build the Uncovered Bands Seed File

**Objective:** Create a hand-curated JSON seed file for the 87 band terms that have no structured source. This is the ONLY manual curation step. Haiku will generate training variations from these seeds.

**File:** `data/raw/uncovered_bands_seed.json`

This file MUST be hand-curated for accuracy. Use FCC orders, auction results, and CFR sections as sources. Each entry:

```json
{
  "band_name": "M-LMS",
  "aliases": ["Multilateration Location and Monitoring Service", "Location and Monitoring Service", "LMS"],
  "freq_low_mhz": 902.0,
  "freq_high_mhz": 928.0,
  "sub_bands": [
    {"name": "M-LMS A Block", "freq_low_mhz": 902.0, "freq_high_mhz": 904.0},
    {"name": "M-LMS B Block", "freq_low_mhz": 904.0, "freq_high_mhz": 907.0},
    {"name": "M-LMS C Block", "freq_low_mhz": 919.0, "freq_high_mhz": 928.0}
  ],
  "fcc_rule_parts": ["90"],
  "fcc_service": "Location and Monitoring Service",
  "context": "Licensed spectrum in the Lower 900 MHz band. NextNav holds M-LMS licenses. Originally allocated for vehicle location services.",
  "source": "47 CFR Part 90, Subpart M"
}
```

**How to generate the initial seed:** Use Haiku 4.5 to draft, then validate each entry:

```python
# Script: scripts/generate_seed.py
# For each of the 87 uncovered bands:
# 1. Ask Haiku: "What is the canonical US FCC frequency range for {band}?
#    Include: freq_low_mhz, freq_high_mhz, FCC rule part, service name, aliases."
# 2. Cross-reference against FARS data and ITU Excel for validation
# 3. Flag any entry where Haiku's freq range doesn't overlap an OfficialBand in Neo4j
# 4. Write to data/raw/uncovered_bands_seed.json
# 5. Print flagged entries for human review
```

**CRITICAL:** Eric MUST review the flagged entries before proceeding. These are the FCC-specific terms where LLMs hallucinate. The seed file is the foundation — errors here propagate into all training data.

**Commit:**
```bash
git add -A && git commit -m "feat: uncovered bands seed file (human-reviewed)"
```

---

### Phase 2: Training Data Generation (Tasks 4-6)

#### Task 4: Design the Training Data Format

**Objective:** Define the exact conversation format for QLoRA training.

**File:** `configs/training_format.yaml`

The training data uses HuggingFace TRL's conversation format:

```json
{
  "messages": [
    {"role": "system", "content": "You are a spectrum regulatory expert. Resolve radio frequency band references to their canonical frequency allocations. Always provide: frequency range in MHz, FCC service name, FCC rule part, ITU region, and any common aliases."},
    {"role": "user", "content": "<question>"},
    {"role": "assistant", "content": "<answer>"}
  ]
}
```

**Question types (7 categories):**

1. **Direct resolution:** "What frequency range is M-LMS?" → JSON with freq_low, freq_high, service, rule_part
2. **Reverse lookup:** "What services are allocated in the 902-928 MHz band?" → List of services
3. **Context-dependent resolution:** "In the context of FCC commercial wireless, what is C-band?" → 3700-3980 MHz (not 4-8 GHz)
4. **Alias resolution:** "What is the Multilateration Location and Monitoring Service?" → M-LMS, 902-928 MHz
5. **Regulatory context:** "What FCC rule part governs the 902-928 MHz band?" → Part 15 (unlicensed), Part 90 (LMS)
6. **Comparison:** "What is the difference between L-band and GPS L1?" → L-band is 1-2 GHz (broad), GPS L1 is 1575.42 MHz (specific)
7. **Filing context extraction:** "The filer mentions 'eLoran as a dissimilar complement to GNSS.' What frequency band does eLoran operate in?" → 90-110 kHz (0.09-0.11 MHz)

**Target dataset size:** ~5,000-8,000 training pairs, split 90/10 train/eval.

---

#### Task 5: Generate Training Data from Structured Sources

**Objective:** Programmatically generate Q&A pairs from the structured sources (no LLM needed for these).

**File:** `src/generators/structured_generator.py`

For each band in `data/structured/all_bands.json`, generate multiple question variations:

```python
def generate_from_band(band: dict) -> list[dict]:
    pairs = []

    # Type 1: Direct resolution
    for alias in [band["band_name"]] + band.get("aliases", []):
        pairs.append({
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"What frequency range is {alias}?"},
                {"role": "assistant", "content": json.dumps({
                    "band_name": band["band_name"],
                    "freq_low_mhz": band["freq_low_mhz"],
                    "freq_high_mhz": band["freq_high_mhz"],
                    "fcc_service": band.get("fcc_service", ""),
                    "fcc_rule_parts": band.get("fcc_rule_parts", []),
                    "aliases": band.get("aliases", []),
                })}
            ]
        })

    # Type 2: Reverse lookup
    pairs.append({
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"What services are allocated in the {band['freq_low_mhz']}-{band['freq_high_mhz']} MHz band?"},
            {"role": "assistant", "content": json.dumps({
                "freq_range": f"{band['freq_low_mhz']}-{band['freq_high_mhz']} MHz",
                "services": band.get("services", []),
                "fcc_rule_parts": band.get("fcc_rule_parts", []),
            })}
        ]
    })

    # Type 5: Regulatory context
    if band.get("fcc_rule_parts"):
        for part in band["fcc_rule_parts"]:
            pairs.append({
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": f"What FCC rule part governs {band['band_name']}?"},
                    {"role": "assistant", "content": f"Part {part} of the FCC rules governs {band['band_name']} ({band['freq_low_mhz']}-{band['freq_high_mhz']} MHz). Service: {band.get('fcc_service', 'N/A')}."}
                ]
            })

    return pairs
```

**Expected output:** ~3,000-4,000 pairs from structured sources alone.
**Write to:** `data/generated/structured_pairs.jsonl`

---

#### Task 6: Generate Training Data for Uncovered Bands via Haiku

**Objective:** Use Claude Haiku 4.5 to generate diverse, high-quality Q&A pairs for the 87 uncovered bands.

**File:** `src/generators/haiku_generator.py`

**Anthropic API configuration:**
```python
import anthropic
client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
# Model: claude-haiku-4-5-20251001
# Set ANTHROPIC_API_KEY from: pass show pi/anthropic
```

**Process for each uncovered band:**

1. Load the seed entry from `data/raw/uncovered_bands_seed.json`
2. Send to Haiku with a meta-prompt asking it to generate 20-30 diverse Q&A pairs per band
3. Include the structured source data as context so Haiku can cross-reference
4. Generate all 7 question types
5. Include filing-context questions using real ECFS corpus evidence (Source 7)

**Meta-prompt template:**

```
You are generating training data for a language model that needs to learn
radio frequency spectrum band designations. Given the following band
definition, generate {n} diverse question-answer pairs.

BAND DEFINITION:
{seed_entry_json}

RELATED OFFICIAL ALLOCATIONS (from FCC Table):
{overlapping_official_bands}

REAL FILING CONTEXT (from FCC docket 25-110):
{evidence_text_samples}

Generate exactly {n} Q&A pairs covering these categories:
1. Direct frequency resolution (5 pairs)
2. Reverse lookup from frequency to service (3 pairs)
3. Context-dependent resolution (3 pairs)
4. Alias resolution (3 pairs)
5. Regulatory context / FCC rule parts (3 pairs)
6. Comparison with similar bands (2 pairs)
7. Filing context extraction (3 pairs)

Return as a JSON array of {"question": "...", "answer": "..."} objects.
Answers should be precise, citing specific frequency ranges in MHz and
FCC rule parts where applicable.
```

**Rate limiting:** Haiku at ~$0.80/M input, ~$4/M output tokens. Budget ~$5-10 for the full run. Use `asyncio` with 5 concurrent requests.

**Expected output:** ~2,000-3,000 pairs from Haiku.
**Write to:** `data/generated/haiku_pairs.jsonl`

**Commit:**
```bash
git add -A && git commit -m "feat: training data generators (structured + Haiku)"
```

---

### Phase 3: Validation & Dataset Assembly (Tasks 7-8)

#### Task 7: Validate Generated Training Data

**Objective:** Cross-check every generated Q&A pair against authoritative sources.

**File:** `src/validators/validate.py`

**Validation rules:**

1. **Frequency range sanity:** freq_low < freq_high, both > 0, both < 300,000 MHz
2. **kHz/MHz/GHz unit consistency:** If band name contains "kHz", freq should be < 1 MHz
3. **OfficialBand overlap:** For every freq range in an answer, verify it overlaps at least one OfficialBand in Neo4j
4. **FCC Rule Part existence:** Every cited Part number must exist in the FCCRulePart nodes
5. **Cross-source consistency:** If the same band appears in multiple sources, freq ranges must agree within 5%
6. **No hallucination check:** Compare Haiku answers against seed file — flag any freq range that differs by >10%

**Output:** `data/generated/validation_report.json` with pass/fail/flag per pair.

**Remove or flag** any pair that fails validation. Human review for flagged pairs.

---

#### Task 8: Assemble Final Dataset

**Objective:** Merge validated pairs into a single HuggingFace-compatible dataset.

**File:** `src/generators/assemble_dataset.py`

**Steps:**

1. Load `data/generated/structured_pairs.jsonl` and `data/generated/haiku_pairs.jsonl`
2. Remove all pairs flagged by validation
3. Deduplicate by question similarity (fuzzy match, >90% = duplicate)
4. Add system message to all pairs (standardize format)
5. Shuffle and split: 90% train, 10% eval
6. Save as HuggingFace `datasets.Dataset`:

```python
from datasets import Dataset
dataset = Dataset.from_list(all_pairs)
dataset = dataset.train_test_split(test_size=0.1, shuffle=True, seed=42)
dataset.save_to_disk("data/final/spectrum-regulatory-qa")
# Also save as JSONL for inspection
```

**Expected final size:** ~5,000-7,000 pairs after dedup and validation.

**Commit:**
```bash
git add -A && git commit -m "feat: validated dataset assembly pipeline"
```

---

### Phase 4: Fine-Tuning (Tasks 9-10)

#### Task 9: Install Fine-Tuning Dependencies

**Objective:** Set up the training environment. This may require a virtualenv to avoid conflicts.

**CRITICAL:** vLLM (Gemma4 inference) must be STOPPED before training — both compete for GPU memory.

```bash
# Stop vLLM
sudo docker stop vllm-gemma4

# Install training deps
pip install --break-system-packages "trl>=0.17.0" "peft>=0.19.0" "bitsandbytes>=0.45.0" \
    "accelerate>=1.5.0" "datasets>=3.0.0" tensorboard

# Verify
python3 -c "import trl, peft, bitsandbytes; print('OK')"
```

---

#### Task 10: Write and Run QLoRA Training Script

**Objective:** Fine-tune Gemma 4 31B-IT using the generated dataset.

**File:** `scripts/train_qlora.py`

Follow Google's official guide exactly, adapted for our dataset:

```python
import torch
from transformers import AutoProcessor, AutoModelForMultimodalLM, BitsAndBytesConfig
from peft import LoraConfig, prepare_model_for_kbit_training
from trl import SFTConfig, SFTTrainer
from datasets import load_from_disk

# Model
model_id = "google/gemma-4-31B-IT"

# QLoRA quantization
quantization_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_compute_dtype=torch.bfloat16,
    bnb_4bit_use_double_quant=True,
)

# LoRA config
peft_config = LoraConfig(
    lora_alpha=8,
    lora_dropout=0.05,
    r=16,
    bias="none",
    target_modules="all-linear",
    task_type="CAUSAL_LM",
)

# Training config
training_args = SFTConfig(
    output_dir="/home/eric/projects/spectrum-lora/results",
    num_train_epochs=3,
    per_device_train_batch_size=1,
    gradient_accumulation_steps=8,
    learning_rate=1e-4,
    warmup_ratio=0.1,
    lr_scheduler_type="cosine",
    bf16=True,
    logging_steps=5,
    eval_strategy="epoch",
    save_strategy="epoch",
    max_seq_length=1024,
    packing=True,
    report_to="tensorboard",
)

# Load dataset
dataset = load_from_disk("data/final/spectrum-regulatory-qa")

# Load model
model = AutoModelForMultimodalLM.from_pretrained(
    model_id,
    quantization_config=quantization_config,
    torch_dtype=torch.bfloat16,
    device_map="auto",
)
model = prepare_model_for_kbit_training(model)

processor = AutoProcessor.from_pretrained(model_id)

# Train
trainer = SFTTrainer(
    model=model,
    processing_class=processor,
    args=training_args,
    train_dataset=dataset["train"],
    eval_dataset=dataset["test"],
    peft_config=peft_config,
)
trainer.train()
trainer.save_model()
```

**Expected training time:** 2-4 hours on RTX Pro 5000 72GB with 5,000-7,000 pairs.

**Post-training:**
```bash
# Restart vLLM after training
sudo docker start vllm-gemma4
```

**Commit:**
```bash
git add -A && git commit -m "feat: QLoRA training script"
```

---

### Phase 5: Evaluation (Task 11)

#### Task 11: Evaluate the Fine-Tuned Model

**Objective:** Test the LoRA adapter against the 20-band test set from our spike.

**File:** `scripts/evaluate.py`

**Test cases (the exact 20 bands from our Gemma4 spike):**

| Band | Expected freq_low | Expected freq_high | Gemma4 (pre-LoRA) |
|---|---|---|---|
| M-LMS | 902 | 928 | WRONG (hallucinated) |
| eLoran | 0.09 | 0.11 | WRONG (1000x off) |
| BPS | 470 | 608 | WRONG (null) |
| GPS L1 | 1575.42 | 1575.42 | Correct |
| GPS L5 | 1176.45 | 1176.45 | WRONG (1104-1117) |
| Part 15 | 902 | 928 | Correct |
| C-band (wireless) | 3700 | 3980 | Partially (3700-3900) |
| n5 | 824 | 894 | Correct |
| Band 12 | 699 | 746 | Correct |
| Wi-Fi HaLow | 902 | 928 | Correct |
| EBS | 2496 | 2690 | Not tested |
| MMDS | 2150 | 2690 | Not tested |
| AWS-3 | 1695 | 1780 | Partially |
| CBRS | 3550 | 3700 | Correct |
| V2X | 5850 | 5925 | Correct |
| SDARS | 2320 | 2345 | Not tested |
| FirstNet | 758 | 768 | Not tested |
| UHF TV | 470 | 608 | Correct |
| Amateur 2m | 144 | 148 | Not tested |
| LMDS | 27500 | 31300 | Not tested |

**Evaluation method:**
1. Load base model + LoRA adapter
2. Run each test case
3. Parse response for freq_low_mhz and freq_high_mhz
4. Score: exact match (±1%), close match (±10%), wrong
5. Compare pre-LoRA vs post-LoRA accuracy

**Success criteria:** Post-LoRA accuracy ≥ 90% on the 20-band test set (pre-LoRA was ~60%).

**Commit:**
```bash
git add -A && git commit -m "feat: evaluation script and results"
```

---

## Risks, Tradeoffs, and Open Questions

### Risks

1. **Gemma 4 31B-IT may not be available on HuggingFace yet** — the model is new. If not available, fall back to `google/gemma-4-12B-IT` (smaller, definitely available) for initial LoRA development, then scale up.

2. **Blackwell sm_120 compatibility** — bitsandbytes/PEFT/TRL may not fully support sm_120 yet. If QLoRA fails, try full-precision LoRA (72GB VRAM should be enough for 31B with LoRA rank 16).

3. **NVFP4 inference compatibility** — the LoRA is trained on the IT (instruction-tuned) model, but production inference uses NVFP4. Merging LoRA weights into NVFP4 may not be straightforward. Alternative: serve the IT model + LoRA adapter directly via vLLM with `--lora-modules`.

4. **Training data quality** — Haiku-generated answers for FCC-specific terms may be wrong. The validation step (Task 7) is critical. Budget time for human review of flagged entries.

5. **vLLM downtime** — training requires stopping vLLM. The ECFS pipeline and any other Gemma4-dependent workflows will be offline for 2-4 hours.

### Tradeoffs

- **Haiku 4.5 vs Sonnet 4 for data generation:** Haiku is 10x cheaper but less reliable on FCC-specific terms. The seed file + validation pipeline compensates. If Haiku quality is insufficient, escalate to Sonnet for the 87 uncovered bands only (~$2-5 extra).

- **Dataset size vs quality:** 5,000-7,000 pairs is modest for LoRA. If evaluation shows underfitting, increase to 15,000-20,000 by generating more variations per band. Training time scales linearly.

- **LoRA rank 16 vs 32:** Google's guide uses r=16. If the model doesn't learn well, increase to r=32 (doubles trainable params, ~50% more VRAM for adapters).

### Open Questions

1. **Should we publish this dataset to HuggingFace?** It would be the first spectrum-regulatory-qa dataset. Good for the community, but exposes Eric's domain knowledge.

2. **Should we include the ECFS corpus evidence text in training?** This teaches the model to extract band references from regulatory prose, not just answer factual questions. More powerful but more complex training data format.

3. **Multi-epoch vs single-epoch with more data?** Google's guide uses 3 epochs. For domain-specific Q&A, 1 epoch with more diverse data may generalize better.

---

## File Summary

| Path | Purpose |
|---|---|
| `src/extractors/neo4j_official.py` | Extract from OfficialBand graph |
| `src/extractors/nrarfcn_3gpp.py` | Extract 3GPP bands |
| `src/extractors/radioing_ieee.py` | Scrape IEEE/ITU band tables |
| `src/extractors/fars_fcc.py` | Parse FARS US FCC allocations |
| `src/extractors/fars_itu.py` | Parse FARS ITU allocations |
| `src/extractors/pycraf_ra769.py` | Extract RA.769 protection bands |
| `src/extractors/ecfs_corpus.py` | Extract ECFS corpus mentions |
| `src/extractors/itu_excel.py` | Parse ITU Chapter 4 Excel |
| `src/extractors/run_all.py` | Orchestrate all extractors |
| `src/generators/structured_generator.py` | Generate Q&A from structured data |
| `src/generators/haiku_generator.py` | Generate Q&A via Haiku 4.5 |
| `src/generators/assemble_dataset.py` | Merge, validate, split dataset |
| `src/validators/validate.py` | Cross-source validation |
| `scripts/generate_seed.py` | Generate + validate uncovered bands seed |
| `scripts/train_qlora.py` | QLoRA fine-tuning script |
| `scripts/evaluate.py` | Post-training evaluation |
| `data/raw/uncovered_bands_seed.json` | Hand-curated seed for 87 uncovered bands |
| `data/structured/all_bands.json` | Merged structured data from all sources |
| `data/generated/structured_pairs.jsonl` | Q&A from structured sources |
| `data/generated/haiku_pairs.jsonl` | Q&A from Haiku |
| `data/final/spectrum-regulatory-qa/` | Final HuggingFace dataset |
| `configs/training_format.yaml` | Training data format spec |
| `results/` | Training checkpoints + TensorBoard logs |

---

**Plan complete. Ready to execute using subagent-driven-development — I'll dispatch a fresh subagent per task with two-stage review. Shall I proceed?**
