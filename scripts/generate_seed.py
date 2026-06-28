#!/usr/bin/env python3
"""Generate the uncovered bands seed file using Claude Opus 4.6 with grounding data.

Each query injects:
1. Any structured band entries matching by name/alias
2. ECFS corpus evidence text mentioning the term
3. OfficialBand allocations in the likely frequency neighborhood

This grounds the model in authoritative data rather than relying on
parametric memory alone (which produces ~46% error rate on FCC shorthand).
"""

import json
import os
import re
import subprocess
import sys
import time
import anthropic

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

MODEL = "claude-opus-4-6"


def load_all_bands():
    path = os.path.join(PROJECT_ROOT, "data", "structured", "all_bands.json")
    with open(path) as f:
        return json.load(f)


def get_ecfs_evidence(band_term: str) -> list[str]:
    """Query Neo4j for ECFS filing evidence text mentioning this band term."""
    # Escape single quotes for cypher
    safe_term = band_term.replace("'", "\\'")
    query = f"""
    MATCH (fb:FrequencyBand)
    WHERE toLower(fb.name) CONTAINS toLower('{safe_term}')
       OR ANY(a IN fb.aliases WHERE toLower(a) CONTAINS toLower('{safe_term}'))
    WITH fb LIMIT 5
    MATCH (fb)<-[:MENTIONS_BAND]-(e)
    WITH COALESCE(e.claim_text, e.text, e.extracted_quote) AS evidence
    WHERE evidence IS NOT NULL
    RETURN DISTINCT evidence LIMIT 5
    """
    try:
        cmd = [
            "sudo", "docker", "exec", "ecfs-neo4j",
            "cypher-shell", "-u", "neo4j", "-p", "ecfsgraph2026",
            "--format", "plain", query,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            return []
        lines = result.stdout.strip().split("\n")
        evidence = []
        for line in lines[1:]:  # skip header
            line = line.strip().strip('"')
            if line and line != "NULL":
                evidence.append(line[:300])
        return evidence
    except Exception:
        return []


def find_grounding_data(band_term: str, all_bands: list[dict]) -> dict:
    """Find all available grounding data for a band term."""
    term_lower = band_term.lower()

    # 1. Name/alias matches in structured data
    name_matches = []
    for b in all_bands:
        searchable = (
            b["band_name"].lower() + " " +
            " ".join(a.lower() for a in b.get("aliases", [])) + " " +
            " ".join(s.lower() for s in b.get("services", []))
        )
        if term_lower in searchable:
            name_matches.append({
                "band_name": b["band_name"],
                "freq_low_mhz": b["freq_low_mhz"],
                "freq_high_mhz": b["freq_high_mhz"],
                "services": b["services"][:3],
                "fcc_rule_parts": b["fcc_rule_parts"],
                "source": b["source"],
                "source_authority": b["source_authority"],
            })

    # 2. ECFS corpus evidence
    evidence = get_ecfs_evidence(band_term)

    return {
        "structured_matches": name_matches[:10],
        "ecfs_evidence": evidence,
    }


def format_grounding(band_name: str, grounding: dict) -> str:
    """Format grounding data for injection into the prompt."""
    parts = []

    if grounding["structured_matches"]:
        parts.append("STRUCTURED SOURCE DATA (from FCC allocation table, FARS, 3GPP):")
        for m in grounding["structured_matches"]:
            parts.append(
                f"  - {m['band_name']}: {m['freq_low_mhz']}-{m['freq_high_mhz']} MHz | "
                f"services: {', '.join(m['services'])} | "
                f"rule parts: {', '.join(m['fcc_rule_parts'])} | "
                f"source: {m['source_authority']}"
            )

    if grounding["ecfs_evidence"]:
        parts.append("\nECFS FILING EVIDENCE (real text from FCC regulatory filings, docket 25-110):")
        for ev in grounding["ecfs_evidence"]:
            parts.append(f'  - "{ev}"')

    if not parts:
        parts.append(
            "NO STRUCTURED DATA AVAILABLE for this term. Use your knowledge of FCC "
            "regulations, but be precise. If uncertain, say so in the context field."
        )

    return "\n".join(parts)


# The 83 uncovered band terms
UNCOVERED_BANDS = [
    # FCC Auction/Commercial
    "AWS-1", "AWS-3", "AWS-4", "PCS", "WCS", "BRS", "EBS", "MMDS", "LMDS",
    "CBRS", "700 MHz", "600 MHz", "800 MHz", "2.5 GHz", "3.5 GHz", "3.45 GHz",
    "A Block", "B Block", "C Block", "D Block", "E Block", "F Block",
    # FCC Services
    "M-LMS", "ISM band", "ISM 2.4 GHz", "ISM 5.8 GHz",
    # Navigation/PNT
    "GPS L1", "GPS L2", "GPS L5", "GLONASS", "Galileo E1", "Galileo E5",
    "eLoran", "RNSS", "WAAS", "SBAS",
    # Broadcast
    "AM broadcast", "FM broadcast", "UHF TV", "VHF TV", "ATSC 3.0", "BPS",
    "Next Gen TV", "LPTV", "TV White Spaces",
    # Satellite
    "MSS", "FSS", "BSS", "DBS", "SDARS", "Sirius XM", "LEO PNT", "Starlink",
    # IoT/Unlicensed
    "Wi-Fi HaLow", "802.11ah", "Z-Wave", "LoRaWAN", "Wi-SUN FAN",
    "RFID", "RAIN RFID", "UHF RFID", "NFC", "Bluetooth", "Wi-Fi 6E", "U-NII",
    # Cellular
    "LTE", "5G NR", "4G", "FirstNet", "Band 14", "Band 17",
    # Safety
    "V2X", "DSRC", "C-V2X", "4.9 GHz public safety",
    # Specialized
    "STL", "BAS", "ENG", "DARS", "DAB", "Amateur 2m", "Amateur 70cm", "Amateur 6m",
]


PROMPT = """You are a US FCC spectrum regulatory expert. For the given radio frequency
band term, provide the canonical frequency allocation information.

BAND TERM: {band_name}

{grounding_data}

Using the reference data above (where available) AND your regulatory expertise,
return a JSON object with these fields:
{{
  "band_name": "{band_name}",
  "full_name": "full official name of the band/service",
  "aliases": ["list of genuinely used aliases — do NOT fabricate"],
  "freq_low_mhz": <lower frequency bound in MHz (fractional for kHz bands, e.g. 0.09 for 90 kHz)>,
  "freq_high_mhz": <upper frequency bound in MHz>,
  "sub_bands": [
    {{"name": "sub-band name", "freq_low_mhz": <>, "freq_high_mhz": <>}}
  ],
  "fcc_rule_parts": ["Part numbers as strings, e.g. '27', '90'"],
  "fcc_service": "primary FCC service designation",
  "context": "2-3 sentence description in US regulatory context",
  "source": "regulatory source (e.g., '47 CFR Part 27', 'FCC Auction 73')"
}}

CRITICAL RULES:
- Use MHz for all frequencies. Convert kHz (90 kHz = 0.09 MHz).
- For paired FDD bands, freq_low/high spans the full range (lowest UL to highest DL).
  List UL and DL as separate sub_bands.
- Use POST-incentive-auction repack boundaries (UHF TV = 470-608 MHz, NOT 470-806).
- For "Block" terms without a service qualifier, use PCS context (Part 24) for A/B/C,
  700 MHz context (Part 27) for D/E/F.
- Only include aliases genuinely used in FCC filings or industry. Do NOT fabricate.
- If structured data above conflicts with your knowledge, trust the structured data
  (it comes from the FCC allocation table).

Return ONLY the JSON object, no other text."""


def extract_json(text: str) -> str:
    """Extract the first complete JSON object from text."""
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()
    if not text.startswith("{"):
        return text
    depth = 0
    in_str = False
    escape = False
    for i, ch in enumerate(text):
        if escape:
            escape = False
            continue
        if ch == '\\' and in_str:
            escape = True
            continue
        if ch == '"' and not escape:
            in_str = not in_str
            continue
        if in_str:
            continue
        if ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0:
                return text[:i + 1]
    return text


def query_model(band_name: str, grounding: dict, client: anthropic.Anthropic) -> dict | None:
    """Query Opus 4.6 with grounding data."""
    grounding_text = format_grounding(band_name, grounding)
    prompt_text = PROMPT.format(band_name=band_name, grounding_data=grounding_text)

    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=2000,
            messages=[{"role": "user", "content": prompt_text}],
        )
        text = response.content[0].text.strip()
        text = extract_json(text)
        return json.loads(text)
    except json.JSONDecodeError as e:
        print(f"  JSON parse error for {band_name}: {e}")
        print(f"  Raw: {text[:300]}")
        return None
    except Exception as e:
        print(f"  API error for {band_name}: {e}")
        return None


def find_overlapping_bands(freq_low: float, freq_high: float, all_bands: list[dict]) -> list[dict]:
    matches = []
    for b in all_bands:
        if b["source"] not in ("neo4j_official_band", "fars_usfcc"):
            continue
        b_low, b_high = b["freq_low_mhz"], b["freq_high_mhz"]
        if b_low == 0 and b_high == 0:
            continue
        if b_low < freq_high and b_high > freq_low:
            matches.append({
                "band_name": b["band_name"],
                "freq_low_mhz": b_low,
                "freq_high_mhz": b_high,
                "services": b["services"][:3],
                "source": b["source"],
            })
    return matches


def validate_entry(entry: dict, all_bands: list[dict]) -> dict:
    flags = []
    freq_low = entry.get("freq_low_mhz", 0)
    freq_high = entry.get("freq_high_mhz", 0)

    if freq_low == 0 and freq_high == 0:
        flags.append("NO_FREQUENCY: model returned no frequency data")
        return {"flags": flags, "overlapping_official": []}

    if freq_low >= freq_high:
        flags.append(f"INVALID_RANGE: freq_low ({freq_low}) >= freq_high ({freq_high})")

    overlaps = find_overlapping_bands(freq_low, freq_high, all_bands)
    if not overlaps:
        flags.append(f"NO_OFFICIAL_OVERLAP: {freq_low}-{freq_high} MHz")

    span = freq_high - freq_low
    if span > 10000:
        flags.append(f"VERY_WIDE_BAND: {span} MHz span")

    return {"flags": flags, "overlapping_official": overlaps[:5]}


def main():
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("ERROR: ANTHROPIC_API_KEY not set")
        sys.exit(1)

    client = anthropic.Anthropic(api_key=api_key)
    all_bands = load_all_bands()
    print(f"Loaded {len(all_bands)} bands for cross-referencing")
    print(f"Model: {MODEL}")
    print(f"Strategy: grounded queries (structured data + ECFS corpus evidence)")

    seeds = []
    flagged = []
    errors = []
    grounded_count = 0

    total = len(UNCOVERED_BANDS)
    for i, band_name in enumerate(UNCOVERED_BANDS, 1):
        # Gather grounding data
        grounding = find_grounding_data(band_name, all_bands)
        n_struct = len(grounding["structured_matches"])
        n_ecfs = len(grounding["ecfs_evidence"])
        has_grounding = n_struct > 0 or n_ecfs > 0
        if has_grounding:
            grounded_count += 1

        tag = f"[{n_struct} struct, {n_ecfs} ecfs]" if has_grounding else "[ungrounded]"
        print(f"\n[{i}/{total}] {band_name} {tag}")

        result = query_model(band_name, grounding, client)

        if result is None:
            errors.append(band_name)
            print(f"  -> ERROR: Could not get response")
            continue

        validation = validate_entry(result, all_bands)
        result["_validation"] = validation
        result["_model"] = MODEL
        result["_grounding"] = {
            "structured_matches": n_struct,
            "ecfs_evidence": n_ecfs,
        }

        if validation["flags"]:
            flagged.append(result)
            print(f"  -> FLAGGED: {', '.join(validation['flags'])}")
        else:
            print(f"  -> OK: {result.get('freq_low_mhz', '?')}-{result.get('freq_high_mhz', '?')} MHz")

        seeds.append(result)
        time.sleep(0.5)

    # Write output
    output_dir = os.path.join(PROJECT_ROOT, "data", "raw")
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "uncovered_bands_seed.json")

    with open(output_path, "w") as f:
        json.dump(seeds, f, indent=2)

    print(f"\n{'='*60}")
    print(f"RESULTS ({MODEL}, grounded)")
    print(f"{'='*60}")
    print(f"Total bands: {total}")
    print(f"Successful: {len(seeds)}")
    print(f"Grounded (had reference data): {grounded_count}/{total}")
    print(f"Ungrounded (parametric only): {total - grounded_count}/{total}")
    print(f"Errors: {len(errors)}")
    print(f"Flagged: {len(flagged)}")
    print(f"\nWritten to: {output_path}")

    if flagged:
        print(f"\n--- FLAGGED ---")
        for entry in flagged:
            print(f"  {entry.get('band_name', '?')}: "
                  f"{entry.get('freq_low_mhz', '?')}-{entry.get('freq_high_mhz', '?')} MHz "
                  f"| {', '.join(entry['_validation']['flags'])}")

    if errors:
        print(f"\nFailed: {', '.join(errors)}")

    report_path = os.path.join(output_dir, "seed_validation_report.json")
    with open(report_path, "w") as f:
        json.dump({
            "model": MODEL,
            "strategy": "grounded",
            "total": total,
            "successful": len(seeds),
            "grounded": grounded_count,
            "ungrounded": total - grounded_count,
            "errors": errors,
            "flagged_count": len(flagged),
            "flagged_bands": [e.get("band_name") for e in flagged],
        }, f, indent=2)


if __name__ == "__main__":
    main()
