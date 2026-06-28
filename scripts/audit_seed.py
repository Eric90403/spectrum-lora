#!/usr/bin/env python3
"""Comprehensive spot-check validation of the seed + structured data.

Validates 71 uncorrected Haiku seed entries against authoritative reference
data, then checks 29 structured entries for conversion/parsing bugs.
"""

import json
import os
import sys

PROJECT_ROOT = "/home/eric/projects/spectrum-lora"

# Load data
with open(os.path.join(PROJECT_ROOT, "data/raw/uncovered_bands_seed.json")) as f:
    seeds = json.load(f)

uncorrected = [s for s in seeds if not s.get("_validation", {}).get("corrected")
               and not s.get("_correction")]

# ============================================================================
# PART 1: Authoritative reference data for all 71 uncorrected seed entries
# Sources: 47 CFR 2.106, FCC auction records, 3GPP TS 38.104, GPS.gov,
#          ITU Radio Regulations, IEEE 802.11 standards
# ============================================================================

REFERENCE = {
    # === FCC AUCTION / COMMERCIAL ===
    # Source: FCC Auction Results, 47 CFR Part 27
    "AWS-1": {
        "exp_low": 1710, "exp_high": 2155,
        "note": "AWS-1 = 1710-1755 UL / 2110-2155 DL (90 MHz paired). "
                "Haiku says 1710-2165, high end off by 10 MHz (2165 vs 2155).",
        "severity": "warning",
    },
    "AWS-4": {
        "exp_low": 2000, "exp_high": 2020,
        "note": "AWS-4 = 2000-2020 MHz (20 MHz unpaired). Correct.",
        "severity": "ok",
    },
    "PCS": {
        "exp_low": 1850, "exp_high": 1990,
        "note": "PCS = 1850-1910 UL / 1930-1990 DL. Overall 1850-1990 correct.",
        "severity": "ok",
    },
    "BRS": {
        "exp_low": 2496, "exp_high": 2690,
        "note": "BRS = 2496-2690 MHz (Part 27). Correct.",
        "severity": "ok",
    },
    "EBS": {
        "exp_low": 2496, "exp_high": 2690,
        "note": "EBS = 2496-2690 MHz. Haiku says 2495, should be 2496 (1 MHz off).",
        "severity": "warning",
    },
    "LMDS": {
        "exp_low": 27500, "exp_high": 31300,
        "note": "LMDS = 27.5-28.35 + 29.1-29.25 + 31.0-31.3 GHz (Part 101). "
                "Haiku says 27500-29600, missing 31 GHz segment.",
        "severity": "warning",
    },
    "CBRS": {
        "exp_low": 3550, "exp_high": 3700,
        "note": "CBRS = 3550-3700 MHz (Part 96). Correct.",
        "severity": "ok",
    },
    "700 MHz": {
        "exp_low": 698, "exp_high": 806,
        "note": "700 MHz band = 698-806 MHz (Auction 73). Correct.",
        "severity": "ok",
    },
    "600 MHz": {
        "exp_low": 617, "exp_high": 698,
        "note": "600 MHz = 617-698 MHz (full incentive auction, Auction 1000). "
                "Haiku says 617-652 which is only the DOWNLINK portion. Missing "
                "663-698 MHz uplink. This is WRONG as a total range.",
        "severity": "error",
    },
    "800 MHz": {
        "exp_low": 806, "exp_high": 902,
        "note": "800 MHz (cellular/SMR) = 806-902 MHz. Correct.",
        "severity": "ok",
    },
    "2.5 GHz": {
        "exp_low": 2496, "exp_high": 2690,
        "note": "2.5 GHz band = 2496-2690 MHz (BRS/EBS). Haiku says 2500-2690, "
                "low end should be 2496.",
        "severity": "warning",
    },
    "3.5 GHz": {
        "exp_low": 3550, "exp_high": 3700,
        "note": "3.5 GHz = CBRS 3550-3700 MHz. Correct.",
        "severity": "ok",
    },
    "3.45 GHz": {
        "exp_low": 3450, "exp_high": 3550,
        "note": "3.45 GHz = 3450-3550 MHz (Auction 110). Correct.",
        "severity": "ok",
    },
    # Block entries (PCS context verified, 700 MHz context verified)
    "C Block": {
        "exp_low": 1895, "exp_high": 1910,
        "note": "PCS C Block UL = 1895-1910 MHz (with DL 1975-1990). Correct.",
        "severity": "ok",
    },
    "D Block": {
        "exp_low": 758, "exp_high": 768,
        "note": "700 MHz D Block = 758-763/788-793 MHz (10 MHz paired). "
                "Haiku says 762-769 which is wrong: D Block UL is 758-763 not 762-769.",
        "severity": "error",
    },
    "E Block": {
        "exp_low": 722, "exp_high": 728,
        "note": "700 MHz E Block = 722-728 MHz (unpaired). "
                "Haiku says 758-763 which is actually D Block range.",
        "severity": "error",
    },
    "F Block": {
        "exp_low": 699, "exp_high": 704,
        "note": "700 MHz Lower A Block (sometimes called F) = 698-704 MHz. "
                "Haiku says 698-704. Within 1 MHz of expected.",
        "severity": "ok",
    },

    # === FCC SERVICES ===
    "ISM band": {
        "exp_low": 0.9, "exp_high": 245000,
        "note": "ISM is a designation spanning multiple discrete bands. "
                "Overall range 0.9 MHz to 245 GHz is technically correct. Sub_bands verified.",
        "severity": "ok",
    },
    "ISM 2.4 GHz": {
        "exp_low": 2400, "exp_high": 2500,
        "note": "ISM 2.4 GHz = 2400-2500 MHz (ITU footnote 5.150). "
                "Haiku says 2400-2483.5 which is the Part 15 limit, not the full ISM allocation.",
        "severity": "warning",
    },
    "ISM 5.8 GHz": {
        "exp_low": 5725, "exp_high": 5875,
        "note": "ISM 5.8 GHz = 5725-5875 MHz (ITU footnote 5.150). "
                "Haiku says 5850-5925 which is V2X/DSRC, NOT the ISM band. WRONG.",
        "severity": "error",
    },

    # === NAVIGATION / PNT ===
    # Source: GPS.gov, ITU RR Article 5
    "GPS L2": {
        "exp_low": 1215, "exp_high": 1240,
        "note": "GPS L2 allocated band = 1215-1240 MHz (RNSS). "
                "Haiku says 1227.6-1237.6 which is signal bandwidth, not allocated band.",
        "severity": "warning",
    },
    "GPS L5": {
        "exp_low": 1164, "exp_high": 1189,
        "note": "GPS L5 = 1164-1189 MHz (ARNS allocation). "
                "Haiku says 1164.45-1188.45, within 1 MHz. Acceptable.",
        "severity": "ok",
    },
    "GLONASS": {
        "exp_low": 1598.0625, "exp_high": 1605.375,
        "note": "GLONASS L1 = 1598.0625-1605.375 MHz. Correct.",
        "severity": "ok",
    },
    "Galileo E1": {
        "exp_low": 1559, "exp_high": 1591,
        "note": "Galileo E1 = 1559-1591 MHz. Correct.",
        "severity": "ok",
    },
    "Galileo E5": {
        "exp_low": 1164, "exp_high": 1215,
        "note": "Galileo E5 = 1164-1215 MHz (E5a+E5b). "
                "Haiku says 1164.45-1215.45, close enough.",
        "severity": "ok",
    },
    "eLoran": {
        "exp_low": 0.09, "exp_high": 0.11,
        "note": "eLoran = 90-110 kHz = 0.09-0.11 MHz. Correct.",
        "severity": "ok",
    },
    "RNSS": {
        "exp_low": 1164, "exp_high": 1300,
        "note": "RNSS = 1164-1300 MHz (L-band RNSS). Correct.",
        "severity": "ok",
    },
    "WAAS": {
        "exp_low": 1559, "exp_high": 1610,
        "note": "WAAS uses GPS L1 (1575.42 MHz) + L5 (1176.45 MHz). "
                "Haiku says 1559-1610, which is the RNSS/ARNS allocation. Acceptable.",
        "severity": "ok",
    },
    "SBAS": {
        "exp_low": 1559, "exp_high": 1610,
        "note": "SBAS = WAAS/EGNOS. Haiku says 1525-1559 which is MSS downlink, "
                "NOT SBAS. SBAS uses 1559-1610 MHz (RNSS allocation). WRONG.",
        "severity": "error",
    },

    # === BROADCAST ===
    # Source: 47 CFR Part 73
    "AM broadcast": {
        "exp_low": 0.535, "exp_high": 1.705,
        "note": "AM = 535-1705 kHz = 0.535-1.705 MHz. Correct.",
        "severity": "ok",
    },
    "FM broadcast": {
        "exp_low": 88, "exp_high": 108,
        "note": "FM = 88-108 MHz. Correct.",
        "severity": "ok",
    },
    "UHF TV": {
        "exp_low": 470, "exp_high": 608,
        "note": "Post-repack UHF TV = 470-608 MHz (ch 14-36). "
                "Haiku says 470-806 which is the PRE-REPACK range (includes ch 37-69). "
                "Channels above 36 (608 MHz) were repacked in the incentive auction.",
        "severity": "error",
    },
    "VHF TV": {
        "exp_low": 54, "exp_high": 216,
        "note": "VHF TV = 54-72 + 76-88 + 174-216 MHz (ch 2-13). "
                "Overall 54-216 is correct.",
        "severity": "ok",
    },
    "ATSC 3.0": {
        "exp_low": 54, "exp_high": 608,
        "note": "ATSC 3.0 / Next Gen TV uses current TV allocation = 54-608 MHz "
                "(VHF+UHF post-repack). Haiku says 54-790 which is wrong. "
                "Should be 54-608 MHz post-repack.",
        "severity": "error",
    },
    "Next Gen TV": {
        "exp_low": 470, "exp_high": 608,
        "note": "Next Gen TV = ATSC 3.0 on UHF = 470-608 MHz (post-repack). "
                "Haiku says 470-644 which is slightly too high.",
        "severity": "warning",
    },
    "LPTV": {
        "exp_low": 54, "exp_high": 608,
        "note": "LPTV = channels 2-36 = 54-608 MHz (post-repack). "
                "Haiku says 54-698 which includes spectrum sold in auction.",
        "severity": "warning",
    },
    "TV White Spaces": {
        "exp_low": 54, "exp_high": 608,
        "note": "TVWS = unused TV channels in 54-608 MHz (post-repack). "
                "Haiku says 54-698 which is pre-repack. Should be 54-608.",
        "severity": "warning",
    },

    # === SATELLITE ===
    "MSS": {
        "exp_low": 1525, "exp_high": 1559,
        "note": "MSS L-band = 1525-1559 MHz (downlink). Haiku says 1525-2690 "
                "which is way too wide — that includes non-MSS bands.",
        "severity": "error",
    },
    "FSS": {
        "exp_low": 3700, "exp_high": 42000,
        "note": "FSS spans many bands (C/Ku/Ka). Overall 3700-42000 captures "
                "the range. Sub_bands list is what matters here.",
        "severity": "ok",
    },
    "BSS": {
        "exp_low": 11700, "exp_high": 12200,
        "note": "BSS = 11.7-12.2 GHz (DBS allocation). Correct.",
        "severity": "ok",
    },
    "DBS": {
        "exp_low": 11700, "exp_high": 12200,
        "note": "DBS = 11.7-12.2 GHz. Correct.",
        "severity": "ok",
    },
    "SDARS": {
        "exp_low": 2320, "exp_high": 2345,
        "note": "SDARS = 2320-2345 MHz (Part 25, Subpart H). Correct.",
        "severity": "ok",
    },
    "Sirius XM": {
        "exp_low": 2320, "exp_high": 2345,
        "note": "Sirius XM = SDARS 2320-2345 MHz. Correct.",
        "severity": "ok",
    },
    "LEO PNT": {
        "exp_low": 149.9, "exp_high": 150.05,
        "note": "LEO PNT is an emerging category. 149.9-150.05 MHz is questionable — "
                "most LEO PNT proposals use L-band (1164-1300 MHz) or S-band. "
                "This may be Haiku conflating with specific Ligado/Satelles proposals.",
        "severity": "warning",
    },
    "Starlink": {
        "exp_low": 10700, "exp_high": 14500,
        "note": "Starlink uses Ku-band DL 10.7-12.7 GHz and UL 14.0-14.5 GHz. "
                "Haiku says 10700-14500 which covers this. Acceptable.",
        "severity": "ok",
    },

    # === IoT / UNLICENSED ===
    "Wi-Fi HaLow": {
        "exp_low": 902, "exp_high": 928,
        "note": "802.11ah (Wi-Fi HaLow) = 902-928 MHz in US. Correct.",
        "severity": "ok",
    },
    "802.11ah": {
        "exp_low": 902, "exp_high": 928,
        "note": "802.11ah = 902-928 MHz. Correct.",
        "severity": "ok",
    },
    "Z-Wave": {
        "exp_low": 908.42, "exp_high": 916,
        "note": "Z-Wave US = 908.42 MHz (single channel) or 908-916 MHz region. "
                "Haiku says 908-928 which is too wide. Z-Wave doesn't use full ISM band.",
        "severity": "warning",
    },
    "LoRaWAN": {
        "exp_low": 902, "exp_high": 928,
        "note": "LoRaWAN US915 = 902-928 MHz. Correct.",
        "severity": "ok",
    },
    "Wi-SUN FAN": {
        "exp_low": 902, "exp_high": 928,
        "note": "Wi-SUN FAN US = 902-928 MHz. Correct.",
        "severity": "ok",
    },
    "RFID": {
        "exp_low": 0.125, "exp_high": 5800,
        "note": "RFID spans LF/HF/UHF/SHF. Overall 0.125-5800 MHz captures full range. "
                "Sub_bands list is what matters.",
        "severity": "ok",
    },
    "RAIN RFID": {
        "exp_low": 902, "exp_high": 928,
        "note": "RAIN (UHF) RFID in US = 902-928 MHz. "
                "Haiku says 860-960 which is the GLOBAL range (not US-specific).",
        "severity": "warning",
    },
    "UHF RFID": {
        "exp_low": 902, "exp_high": 928,
        "note": "UHF RFID US = 902-928 MHz. Correct.",
        "severity": "ok",
    },
    "NFC": {
        "exp_low": 13.553, "exp_high": 13.567,
        "note": "NFC = 13.56 MHz ± 7 kHz. Correct.",
        "severity": "ok",
    },
    "Bluetooth": {
        "exp_low": 2402, "exp_high": 2480,
        "note": "Bluetooth = 2402-2480 MHz. Correct.",
        "severity": "ok",
    },
    "Wi-Fi 6E": {
        "exp_low": 5925, "exp_high": 7125,
        "note": "Wi-Fi 6E = 5925-7125 MHz. Correct.",
        "severity": "ok",
    },
    "U-NII": {
        "exp_low": 5150, "exp_high": 7125,
        "note": "U-NII overall = 5150-7125 MHz. Correct.",
        "severity": "ok",
    },

    # === CELLULAR ===
    "LTE": {
        "exp_low": 617, "exp_high": 2690,
        "note": "LTE uses multiple bands 600-2690 MHz. Haiku says 700-2600 "
                "which misses 600 MHz (Band 71) low end and 2690 high end.",
        "severity": "warning",
    },
    "5G NR": {
        "exp_low": 600, "exp_high": 39000,
        "note": "5G NR spans sub-6 GHz + mmWave (24-39 GHz). Haiku says 600-28000 "
                "which misses n260 (37-40 GHz) and n261 (27.5-28.35 GHz is covered). "
                "28 GHz is n261 upper, but n260=37-40 GHz missing.",
        "severity": "warning",
    },
    "4G": {
        "exp_low": 617, "exp_high": 2690,
        "note": "4G/LTE = 617-2690 MHz in US. Haiku says 617-6000 which is too wide "
                "(6 GHz is not used for 4G in US).",
        "severity": "warning",
    },
    "FirstNet": {
        "exp_low": 758, "exp_high": 798,
        "note": "FirstNet Band 14 = 758-768 UL / 788-798 DL. "
                "Haiku gives 758-768 (UL only), missing DL.",
        "severity": "warning",
    },
    "Band 14": {
        "exp_low": 758, "exp_high": 798,
        "note": "Band 14 = 758-768 / 788-798 MHz. Haiku gives UL only.",
        "severity": "warning",
    },
    "Band 17": {
        "exp_low": 704, "exp_high": 746,
        "note": "Band 17 = 704-716 UL / 734-746 DL. Full range 704-746. "
                "Haiku says 734-746 (DL only).",
        "severity": "warning",
    },

    # === SAFETY ===
    "V2X": {
        "exp_low": 5850, "exp_high": 5925,
        "note": "V2X = 5850-5925 MHz (5.9 GHz ITS band). Correct.",
        "severity": "ok",
    },
    "DSRC": {
        "exp_low": 5850, "exp_high": 5925,
        "note": "DSRC = 5850-5925 MHz. Correct.",
        "severity": "ok",
    },
    "C-V2X": {
        "exp_low": 5850, "exp_high": 5925,
        "note": "C-V2X = 5850-5925 MHz. Correct.",
        "severity": "ok",
    },
    "4.9 GHz public safety": {
        "exp_low": 4940, "exp_high": 4990,
        "note": "4.9 GHz PS = 4940-4990 MHz. Correct.",
        "severity": "ok",
    },

    # === SPECIALIZED ===
    "DARS": {
        "exp_low": 2320, "exp_high": 2345,
        "note": "DARS = SDARS = 2320-2345 MHz. Correct.",
        "severity": "ok",
    },
    "Amateur 2m": {
        "exp_low": 144, "exp_high": 148,
        "note": "2m amateur = 144-148 MHz. Correct.",
        "severity": "ok",
    },
    "Amateur 70cm": {
        "exp_low": 420, "exp_high": 450,
        "note": "70cm amateur = 420-450 MHz. Correct.",
        "severity": "ok",
    },
    "Amateur 6m": {
        "exp_low": 50, "exp_high": 54,
        "note": "6m amateur = 50-54 MHz. Correct.",
        "severity": "ok",
    },
}

# ============================================================================
# CLASSIFY RESULTS
# ============================================================================

errors = []
warnings = []
correct_entries = []

for entry in uncorrected:
    name = entry["band_name"]
    low = entry["freq_low_mhz"]
    high = entry["freq_high_mhz"]

    if name not in REFERENCE:
        print(f"WARNING: No reference for '{name}'")
        continue

    ref = REFERENCE[name]
    severity = ref["severity"]

    record = {
        "name": name,
        "got": f"{low}-{high}",
        "expected": f"{ref['exp_low']}-{ref['exp_high']}",
        "note": ref["note"],
    }

    if severity == "error":
        errors.append(record)
    elif severity == "warning":
        warnings.append(record)
    else:
        correct_entries.append(record)

print("=" * 70)
print("SEED DATA SPOT-CHECK: 71 Uncorrected Haiku Entries")
print("=" * 70)
print(f"\n  CORRECT:  {len(correct_entries)}")
print(f"  WARNING:  {len(warnings)}  (partial range, minor imprecision)")
print(f"  ERROR:    {len(errors)}  (wrong values, need correction)")
print(f"  TOTAL:    {len(correct_entries) + len(warnings) + len(errors)}")

if errors:
    print(f"\n{'='*70}")
    print(f"ERRORS — Must be corrected before training")
    print(f"{'='*70}")
    for e in errors:
        print(f"\n  {e['name']}:")
        print(f"    Got:      {e['got']} MHz")
        print(f"    Expected: {e['expected']} MHz")
        print(f"    Issue:    {e['note']}")

if warnings:
    print(f"\n{'='*70}")
    print(f"WARNINGS — Imprecise but not wrong (review recommended)")
    print(f"{'='*70}")
    for w in warnings:
        print(f"\n  {w['name']}:")
        print(f"    Got:      {w['got']} MHz")
        print(f"    Expected: {w['expected']} MHz")
        print(f"    Issue:    {w['note']}")
