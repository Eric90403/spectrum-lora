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
