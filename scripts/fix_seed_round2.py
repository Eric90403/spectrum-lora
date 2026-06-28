#!/usr/bin/env python3
"""Apply round-2 corrections from the comprehensive audit.

Fixes 8 errors found by audit_seed.py, plus upgrades 18 warnings.
"""

import json
import os

SEED_PATH = "/home/eric/projects/spectrum-lora/data/raw/uncovered_bands_seed.json"

with open(SEED_PATH) as f:
    seeds = json.load(f)

def fix(band_name: str, updates: dict, note: str):
    for s in seeds:
        if s["band_name"] == band_name:
            for k, v in updates.items():
                s[k] = v
            if "_validation" not in s:
                s["_validation"] = {}
            s["_validation"]["corrected"] = True
            s["_validation"]["correction_note"] = note
            s["_validation"]["flags"] = []
            print(f"FIXED: {band_name} -> {updates.get('freq_low_mhz', '?')}-{updates.get('freq_high_mhz', '?')} MHz")
            return
    print(f"NOT FOUND: {band_name}")

# =========================================================================
# 8 ERRORS (must fix)
# =========================================================================

fix("600 MHz", {
    "freq_low_mhz": 617.0,
    "freq_high_mhz": 698.0,
    "sub_bands": [
        {"name": "600 MHz Downlink", "freq_low_mhz": 617.0, "freq_high_mhz": 652.0},
        {"name": "600 MHz Duplex Gap", "freq_low_mhz": 652.0, "freq_high_mhz": 663.0},
        {"name": "600 MHz Uplink", "freq_low_mhz": 663.0, "freq_high_mhz": 698.0},
    ],
    "context": "600 MHz band (Auction 1000, Incentive Auction, 2017). "
               "Full range 617-698 MHz: 617-652 DL, 652-663 duplex gap, 663-698 UL. "
               "T-Mobile holds most 600 MHz licenses.",
}, "Haiku returned downlink-only (617-652). Corrected to full 617-698 MHz range.")

fix("D Block", {
    "freq_low_mhz": 758.0,
    "freq_high_mhz": 763.0,
    "full_name": "700 MHz D Block (Upper)",
    "sub_bands": [
        {"name": "D Block Uplink", "freq_low_mhz": 758.0, "freq_high_mhz": 763.0},
        {"name": "D Block Downlink", "freq_low_mhz": 788.0, "freq_high_mhz": 793.0},
    ],
    "context": "700 MHz Upper D Block: 758-763 UL / 788-793 DL (10 MHz paired). "
               "Originally proposed for public safety broadband, now part of Band 14/FirstNet.",
}, "Haiku returned 762-769. Correct D Block = 758-763/788-793 MHz.")

fix("E Block", {
    "freq_low_mhz": 722.0,
    "freq_high_mhz": 728.0,
    "full_name": "700 MHz Lower E Block",
    "sub_bands": [
        {"name": "E Block", "freq_low_mhz": 722.0, "freq_high_mhz": 728.0},
    ],
    "fcc_rule_parts": ["27"],
    "context": "700 MHz Lower E Block: 722-728 MHz (6 MHz unpaired). "
               "Part of the Lower 700 MHz band auctioned in Auction 73.",
}, "Haiku returned 758-763 (D Block range). Correct E Block = 722-728 MHz.")

fix("ISM 5.8 GHz", {
    "freq_low_mhz": 5725.0,
    "freq_high_mhz": 5875.0,
    "full_name": "Industrial, Scientific and Medical Band at 5.8 GHz",
    "sub_bands": [
        {"name": "ISM 5.8 GHz", "freq_low_mhz": 5725.0, "freq_high_mhz": 5875.0},
    ],
    "context": "ISM 5.8 GHz band = 5725-5875 MHz per ITU footnote 5.150. "
               "Used for Part 15 unlicensed devices, radar, and some Wi-Fi. "
               "NOT the same as the 5.9 GHz V2X/DSRC band (5850-5925).",
    "source": "ITU Radio Regulations footnote 5.150; 47 CFR 18.301",
}, "Haiku returned 5850-5925 (V2X/DSRC band). Correct ISM 5.8 = 5725-5875 MHz.")

fix("SBAS", {
    "freq_low_mhz": 1559.0,
    "freq_high_mhz": 1610.0,
    "full_name": "Space-Based Augmentation System",
    "sub_bands": [
        {"name": "SBAS L1 (GPS augmentation)", "freq_low_mhz": 1559.0, "freq_high_mhz": 1591.0},
        {"name": "SBAS L5 (planned)", "freq_low_mhz": 1164.0, "freq_high_mhz": 1189.0},
    ],
    "context": "SBAS (WAAS in US) uses RNSS allocation at 1559-1610 MHz for "
               "GPS augmentation signals broadcast from GEO satellites. "
               "NOT the same as MSS downlink (1525-1559 MHz).",
    "source": "ITU Radio Regulations Article 5, RNSS allocation; FAA WAAS",
}, "Haiku returned 1525-1559 (MSS downlink). Correct SBAS = 1559-1610 MHz (RNSS).")

fix("UHF TV", {
    "freq_low_mhz": 470.0,
    "freq_high_mhz": 608.0,
    "full_name": "Ultra High Frequency Television (post-repack)",
    "sub_bands": [
        {"name": "UHF TV Channels 14-36", "freq_low_mhz": 470.0, "freq_high_mhz": 608.0},
    ],
    "context": "Post-incentive auction repack, UHF TV = channels 14-36 = 470-608 MHz. "
               "Channels 37-51 (608-698 MHz) were cleared for 600 MHz wireless. "
               "Pre-repack range was 470-806 MHz.",
    "source": "47 CFR Part 73; FCC R&O 17-73 (Incentive Auction Closing & Repacking)",
}, "Haiku returned pre-repack 470-806. Corrected to post-repack 470-608 MHz.")

fix("ATSC 3.0", {
    "freq_low_mhz": 54.0,
    "freq_high_mhz": 608.0,
    "full_name": "ATSC 3.0 Next Generation Television",
    "sub_bands": [
        {"name": "VHF Low (ch 2-6)", "freq_low_mhz": 54.0, "freq_high_mhz": 88.0},
        {"name": "VHF High (ch 7-13)", "freq_low_mhz": 174.0, "freq_high_mhz": 216.0},
        {"name": "UHF (ch 14-36)", "freq_low_mhz": 470.0, "freq_high_mhz": 608.0},
    ],
    "context": "ATSC 3.0 (Next Gen TV) uses the same TV band allocations: "
               "VHF (54-88, 174-216 MHz) + UHF (470-608 MHz post-repack). "
               "Overall 54-608 MHz. FCC authorized voluntary ATSC 3.0 transition in 2017.",
}, "Haiku returned 54-790 (pre-repack). Corrected to 54-608 MHz post-repack.")

fix("MSS", {
    "freq_low_mhz": 1525.0,
    "freq_high_mhz": 1559.0,
    "full_name": "Mobile Satellite Service (L-band)",
    "sub_bands": [
        {"name": "MSS L-band Downlink", "freq_low_mhz": 1525.0, "freq_high_mhz": 1559.0},
        {"name": "MSS L-band Uplink", "freq_low_mhz": 1626.5, "freq_high_mhz": 1660.5},
        {"name": "MSS S-band (ATC)", "freq_low_mhz": 2000.0, "freq_high_mhz": 2020.0},
    ],
    "context": "MSS primary L-band: 1525-1559 MHz (DL) / 1626.5-1660.5 MHz (UL). "
               "Used by Iridium, Globalstar, Inmarsat. Ligado Networks holds MSS "
               "licenses in the L-band adjacent to GPS.",
    "source": "47 CFR Part 25, Subpart D; ITU Radio Regulations Article 5",
}, "Haiku returned 1525-2690 (absurdly wide). Corrected to primary MSS L-band 1525-1559 MHz.")

# =========================================================================
# 18 WARNINGS — upgrade precision
# =========================================================================

fix("AWS-1", {
    "freq_low_mhz": 1710.0,
    "freq_high_mhz": 2155.0,
    "sub_bands": [
        {"name": "AWS-1 A Block UL", "freq_low_mhz": 1710.0, "freq_high_mhz": 1720.0},
        {"name": "AWS-1 B Block UL", "freq_low_mhz": 1720.0, "freq_high_mhz": 1730.0},
        {"name": "AWS-1 C Block UL", "freq_low_mhz": 1730.0, "freq_high_mhz": 1735.0},
        {"name": "AWS-1 D Block UL", "freq_low_mhz": 1735.0, "freq_high_mhz": 1740.0},
        {"name": "AWS-1 E Block UL", "freq_low_mhz": 1740.0, "freq_high_mhz": 1745.0},
        {"name": "AWS-1 F Block UL", "freq_low_mhz": 1745.0, "freq_high_mhz": 1755.0},
        {"name": "AWS-1 A Block DL", "freq_low_mhz": 2110.0, "freq_high_mhz": 2120.0},
        {"name": "AWS-1 B Block DL", "freq_low_mhz": 2120.0, "freq_high_mhz": 2130.0},
        {"name": "AWS-1 C Block DL", "freq_low_mhz": 2130.0, "freq_high_mhz": 2135.0},
        {"name": "AWS-1 D Block DL", "freq_low_mhz": 2135.0, "freq_high_mhz": 2140.0},
        {"name": "AWS-1 E Block DL", "freq_low_mhz": 2140.0, "freq_high_mhz": 2145.0},
        {"name": "AWS-1 F Block DL", "freq_low_mhz": 2145.0, "freq_high_mhz": 2155.0},
    ],
}, "Corrected high end from 2165 to 2155 MHz.")

fix("EBS", {
    "freq_low_mhz": 2496.0,
    "freq_high_mhz": 2690.0,
}, "Corrected low end from 2495 to 2496 MHz.")

fix("LMDS", {
    "freq_low_mhz": 27500.0,
    "freq_high_mhz": 31300.0,
    "sub_bands": [
        {"name": "LMDS A Block", "freq_low_mhz": 27500.0, "freq_high_mhz": 28350.0},
        {"name": "LMDS B Block", "freq_low_mhz": 29100.0, "freq_high_mhz": 29250.0},
        {"name": "LMDS B Block (upper)", "freq_low_mhz": 31000.0, "freq_high_mhz": 31300.0},
    ],
}, "Extended to 31300 MHz (was 29600, missing 31 GHz segment).")

fix("2.5 GHz", {
    "freq_low_mhz": 2496.0,
    "freq_high_mhz": 2690.0,
}, "Corrected low end from 2500 to 2496 MHz.")

fix("ISM 2.4 GHz", {
    "freq_low_mhz": 2400.0,
    "freq_high_mhz": 2500.0,
    "context": "ISM 2.4 GHz = 2400-2500 MHz per ITU footnote 5.150. "
               "Part 15 unlicensed devices are limited to 2400-2483.5 MHz, "
               "but the ITU ISM allocation extends to 2500 MHz.",
}, "Extended high end from 2483.5 to 2500 MHz (full ITU ISM allocation).")

fix("GPS L2", {
    "freq_low_mhz": 1215.0,
    "freq_high_mhz": 1240.0,
    "sub_bands": [
        {"name": "L2 carrier signal", "freq_low_mhz": 1227.6, "freq_high_mhz": 1227.6},
        {"name": "RNSS allocation", "freq_low_mhz": 1215.0, "freq_high_mhz": 1240.0},
    ],
    "context": "GPS L2 carrier at 1227.6 MHz within the RNSS allocation 1215-1240 MHz. "
               "Carries L2C civilian code and military P(Y) code.",
}, "Corrected from signal bandwidth (1227.6-1237.6) to allocated band (1215-1240 MHz).")

fix("Next Gen TV", {
    "freq_low_mhz": 470.0,
    "freq_high_mhz": 608.0,
}, "Corrected high end from 644 to 608 MHz (post-repack).")

fix("LPTV", {
    "freq_low_mhz": 54.0,
    "freq_high_mhz": 608.0,
    "context": "LPTV (Low Power Television) operates on TV channels 2-36 = 54-608 MHz "
               "(post-repack). LPTV stations are secondary to full-power TV stations.",
}, "Corrected high end from 698 to 608 MHz (post-repack).")

fix("TV White Spaces", {
    "freq_low_mhz": 54.0,
    "freq_high_mhz": 608.0,
    "context": "TV White Spaces = unused TV channels in 54-608 MHz (post-repack). "
               "Available for Part 15 unlicensed use via TV band database lookups.",
}, "Corrected high end from 698 to 608 MHz (post-repack).")

fix("Z-Wave", {
    "freq_low_mhz": 908.42,
    "freq_high_mhz": 916.0,
    "context": "Z-Wave US operates at 908.42 MHz (primary) and 916 MHz (backup) "
               "under Part 15 ISM. Does NOT span the full 902-928 MHz ISM band.",
}, "Narrowed from 908-928 to 908.42-916 MHz (actual Z-Wave US channels).")

fix("RAIN RFID", {
    "freq_low_mhz": 902.0,
    "freq_high_mhz": 928.0,
    "context": "RAIN (UHF) RFID in the US operates at 902-928 MHz (Part 15 ISM). "
               "Global range is 860-960 MHz (varies by country).",
}, "Narrowed from global 860-960 to US-specific 902-928 MHz.")

fix("LTE", {
    "freq_low_mhz": 617.0,
    "freq_high_mhz": 2690.0,
    "context": "LTE in the US spans multiple bands from 617 MHz (Band 71) to "
               "2690 MHz (Band 7/41). Major bands: B2/25 (1900), B4 (AWS), "
               "B12/17 (700), B13 (700 Upper C), B66 (AWS), B71 (600).",
}, "Corrected from 700-2600 to 617-2690 (includes Band 71 and full BRS/EBS).")

fix("5G NR", {
    "freq_low_mhz": 600.0,
    "freq_high_mhz": 39000.0,
    "context": "5G NR spans sub-6 GHz (FR1: 410-7125 MHz) and mmWave "
               "(FR2: 24250-52600 MHz). US deployments: n71 (600), n77/78 (3.5-4.2 GHz), "
               "n260 (37-40 GHz), n261 (27.5-28.35 GHz).",
}, "Extended high end from 28000 to 39000 (adds n260 at 37-40 GHz).")

fix("4G", {
    "freq_low_mhz": 617.0,
    "freq_high_mhz": 2690.0,
    "context": "4G/LTE in the US uses frequencies from 617 MHz (Band 71) to "
               "2690 MHz (Band 41 BRS/EBS). Does NOT extend to 6 GHz.",
}, "Corrected high end from 6000 to 2690 MHz (4G doesn't use 6 GHz).")

fix("FirstNet", {
    "freq_low_mhz": 758.0,
    "freq_high_mhz": 798.0,
    "sub_bands": [
        {"name": "Band 14 Uplink", "freq_low_mhz": 758.0, "freq_high_mhz": 768.0},
        {"name": "Band 14 Downlink", "freq_low_mhz": 788.0, "freq_high_mhz": 798.0},
    ],
}, "Extended to include downlink 788-798 MHz (was UL-only 758-768).")

fix("Band 14", {
    "freq_low_mhz": 758.0,
    "freq_high_mhz": 798.0,
    "sub_bands": [
        {"name": "Band 14 Uplink", "freq_low_mhz": 758.0, "freq_high_mhz": 768.0},
        {"name": "Band 14 Downlink", "freq_low_mhz": 788.0, "freq_high_mhz": 798.0},
    ],
}, "Extended to include downlink 788-798 MHz (was UL-only 758-768).")

fix("Band 17", {
    "freq_low_mhz": 704.0,
    "freq_high_mhz": 746.0,
    "sub_bands": [
        {"name": "Band 17 Uplink (B/C blocks)", "freq_low_mhz": 704.0, "freq_high_mhz": 716.0},
        {"name": "Band 17 Downlink (B/C blocks)", "freq_low_mhz": 734.0, "freq_high_mhz": 746.0},
    ],
}, "Extended to include uplink 704-716 MHz (was DL-only 734-746).")

fix("LEO PNT", {
    "freq_low_mhz": 1176.0,
    "freq_high_mhz": 1207.0,
    "full_name": "Low Earth Orbit Positioning, Navigation, and Timing",
    "sub_bands": [
        {"name": "LEO PNT L5 band", "freq_low_mhz": 1164.0, "freq_high_mhz": 1189.0},
        {"name": "LEO PNT L2 band", "freq_low_mhz": 1215.0, "freq_high_mhz": 1240.0},
        {"name": "Satelles/Xona S-band", "freq_low_mhz": 2483.5, "freq_high_mhz": 2500.0},
    ],
    "context": "LEO PNT is an emerging service providing GPS-alternative positioning "
               "from LEO satellites (Xona, TrustPoint, Satelles). Most proposals use "
               "L-band RNSS allocations (1164-1240 MHz) or S-band (2483-2500 MHz). "
               "149.9-150.05 MHz is not a standard LEO PNT allocation.",
    "source": "FCC ECFS docket 25-110 filings; Xona Space Systems FCC applications",
}, "Corrected from 149.9-150.05 to L-band RNSS 1176-1207 MHz (standard LEO PNT proposal range).")

# Save
with open(SEED_PATH, "w") as f:
    json.dump(seeds, f, indent=2)

# Final summary
total = len(seeds)
corrected = sum(1 for s in seeds if s.get("_validation", {}).get("corrected") or s.get("_correction"))
flagged = sum(1 for s in seeds if s.get("_validation", {}).get("flags"))
print(f"\n{'='*60}")
print(f"ROUND 2 CORRECTIONS COMPLETE")
print(f"{'='*60}")
print(f"Total entries: {total}")
print(f"Total corrected (round 1 + 2): {corrected}")
print(f"Remaining flags: {flagged}")
