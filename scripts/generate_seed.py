#!/usr/bin/env python3
"""Generate the uncovered bands seed file using Claude Haiku 4.5.

For each of the 87 uncovered band terms:
1. Ask Haiku for canonical FCC frequency range + metadata
2. Cross-reference against FARS and Neo4j OfficialBand data
3. Flag mismatches for human review
4. Write to data/raw/uncovered_bands_seed.json
"""

import json
import os
import sys
import time
import anthropic

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

# Load FARS data for cross-referencing
def load_all_bands():
    path = os.path.join(PROJECT_ROOT, "data", "structured", "all_bands.json")
    with open(path) as f:
        return json.load(f)


# The 87 uncovered band terms (from the plan)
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


HAIKU_PROMPT = """You are a US FCC spectrum regulatory expert. For the given radio frequency
band term, provide the canonical frequency allocation information.

BAND TERM: {band_name}

Return a JSON object with these fields:
{{
  "band_name": "{band_name}",
  "full_name": "full official name of the band/service",
  "aliases": ["list of common aliases or alternative names"],
  "freq_low_mhz": <lower frequency bound in MHz (use fractional MHz for kHz bands, e.g. 0.09 for 90 kHz)>,
  "freq_high_mhz": <upper frequency bound in MHz>,
  "sub_bands": [
    {{"name": "sub-band name", "freq_low_mhz": <>, "freq_high_mhz": <>}}
  ],
  "fcc_rule_parts": ["list of relevant FCC Part numbers as strings"],
  "fcc_service": "primary FCC service designation",
  "context": "2-3 sentence description of this band in US regulatory context",
  "source": "regulatory source (e.g., '47 CFR Part 27', 'FCC Auction 73')"
}}

IMPORTANT:
- Use MHz for all frequencies. For kHz bands, convert (e.g., 90 kHz = 0.09 MHz).
- For bands that span multiple blocks (like 700 MHz), give the full range.
- For generic terms (like "ISM band"), list the most common US allocations.
- sub_bands should list named sub-divisions if they exist (auction blocks, guard bands, etc.)
- Include ONLY the US FCC context (ITU Region 2).
- Be precise about frequency boundaries — use exact auction/rule part boundaries.

Return ONLY the JSON object, no other text."""


def query_haiku(band_name: str, client: anthropic.Anthropic) -> dict | None:
    """Query Haiku 4.5 for band information."""
    try:
        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=2000,
            messages=[{
                "role": "user",
                "content": HAIKU_PROMPT.format(band_name=band_name),
            }],
        )
        text = response.content[0].text.strip()
        # Strip markdown code blocks if present
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            if text.endswith("```"):
                text = text[:-3]
            text = text.strip()
        return json.loads(text)
    except json.JSONDecodeError as e:
        print(f"  JSON parse error for {band_name}: {e}")
        print(f"  Raw response: {text[:200]}")
        return None
    except Exception as e:
        print(f"  API error for {band_name}: {e}")
        return None


def find_overlapping_bands(freq_low: float, freq_high: float, all_bands: list[dict]) -> list[dict]:
    """Find OfficialBand entries that overlap with the given frequency range."""
    matches = []
    for b in all_bands:
        if b["source"] not in ("neo4j_official_band", "fars_usfcc"):
            continue
        b_low = b["freq_low_mhz"]
        b_high = b["freq_high_mhz"]
        if b_low == 0 and b_high == 0:
            continue
        # Check overlap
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
    """Cross-reference Haiku's answer against authoritative sources."""
    flags = []
    freq_low = entry.get("freq_low_mhz", 0)
    freq_high = entry.get("freq_high_mhz", 0)

    if freq_low == 0 and freq_high == 0:
        flags.append("NO_FREQUENCY: Haiku returned no frequency data")
        return {"flags": flags, "overlapping_official": []}

    if freq_low >= freq_high:
        flags.append(f"INVALID_RANGE: freq_low ({freq_low}) >= freq_high ({freq_high})")

    # Find overlapping official bands
    overlaps = find_overlapping_bands(freq_low, freq_high, all_bands)
    if not overlaps:
        flags.append(f"NO_OFFICIAL_OVERLAP: {freq_low}-{freq_high} MHz has no matching OfficialBand")

    # Check for suspiciously large or small ranges
    span = freq_high - freq_low
    if span > 10000:  # > 10 GHz span
        flags.append(f"VERY_WIDE_BAND: {span} MHz span seems too large")

    return {
        "flags": flags,
        "overlapping_official": overlaps[:5],
    }


def main():
    # Set up Anthropic client
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("ERROR: ANTHROPIC_API_KEY not set. Run: export ANTHROPIC_API_KEY=$(pass show pi/anthropic)")
        sys.exit(1)

    client = anthropic.Anthropic(api_key=api_key)
    all_bands = load_all_bands()
    print(f"Loaded {len(all_bands)} bands for cross-referencing")

    seeds = []
    flagged = []
    errors = []

    total = len(UNCOVERED_BANDS)
    for i, band_name in enumerate(UNCOVERED_BANDS, 1):
        print(f"\n[{i}/{total}] Querying Haiku for: {band_name}")
        result = query_haiku(band_name, client)

        if result is None:
            errors.append(band_name)
            print(f"  -> ERROR: Could not get response")
            continue

        # Validate against authoritative sources
        validation = validate_entry(result, all_bands)
        result["_validation"] = validation

        if validation["flags"]:
            flagged.append(result)
            print(f"  -> FLAGGED: {', '.join(validation['flags'])}")
        else:
            print(f"  -> OK: {result.get('freq_low_mhz', '?')}-{result.get('freq_high_mhz', '?')} MHz")
            overlaps = validation["overlapping_official"]
            if overlaps:
                print(f"     Confirmed by {len(overlaps)} official band(s)")

        seeds.append(result)

        # Rate limiting — be gentle with the API
        time.sleep(0.3)

    # Write output
    output_dir = os.path.join(PROJECT_ROOT, "data", "raw")
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "uncovered_bands_seed.json")

    with open(output_path, "w") as f:
        json.dump(seeds, f, indent=2)

    print(f"\n{'='*60}")
    print(f"RESULTS")
    print(f"{'='*60}")
    print(f"Total bands: {total}")
    print(f"Successful: {len(seeds)}")
    print(f"Errors: {len(errors)}")
    print(f"Flagged for review: {len(flagged)}")
    print(f"\nWritten to: {output_path}")

    if flagged:
        print(f"\n{'='*60}")
        print(f"FLAGGED ENTRIES (require human review)")
        print(f"{'='*60}")
        for entry in flagged:
            flags = entry["_validation"]["flags"]
            print(f"\n  {entry.get('band_name', '?')}: "
                  f"{entry.get('freq_low_mhz', '?')}-{entry.get('freq_high_mhz', '?')} MHz")
            for flag in flags:
                print(f"    ! {flag}")

    if errors:
        print(f"\nFailed bands: {', '.join(errors)}")

    # Write validation report
    report_path = os.path.join(output_dir, "seed_validation_report.json")
    with open(report_path, "w") as f:
        json.dump({
            "total": total,
            "successful": len(seeds),
            "errors": errors,
            "flagged_count": len(flagged),
            "flagged_bands": [e.get("band_name") for e in flagged],
        }, f, indent=2)
    print(f"Validation report: {report_path}")


if __name__ == "__main__":
    main()
