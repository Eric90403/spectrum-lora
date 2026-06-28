#!/usr/bin/env python3
"""Apply corrections to the Haiku-generated seed file.

Fixes entries where Haiku hallucinated or produced incorrect data.
Each correction is documented with the authoritative source.
"""

import json
import os

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED_PATH = os.path.join(PROJECT_ROOT, "data", "raw", "uncovered_bands_seed.json")

# Manual corrections for known-wrong entries
# Source: FCC rules, auction records, CFR sections
CORRECTIONS = {
    "M-LMS": {
        "band_name": "M-LMS",
        "full_name": "Multilateration Location and Monitoring Service",
        "aliases": ["LMS", "Location and Monitoring Service",
                    "Multilateration LMS", "M-LMS"],
        "freq_low_mhz": 902.0,
        "freq_high_mhz": 928.0,
        "sub_bands": [
            {"name": "M-LMS A Block", "freq_low_mhz": 902.0, "freq_high_mhz": 904.0},
            {"name": "M-LMS B Block", "freq_low_mhz": 904.0, "freq_high_mhz": 907.0},
            {"name": "M-LMS C Block", "freq_low_mhz": 919.0, "freq_high_mhz": 928.0},
        ],
        "fcc_rule_parts": ["90"],
        "fcc_service": "Location and Monitoring Service",
        "context": "Licensed spectrum in the Lower 900 MHz band (902-928 MHz). "
                   "NextNav holds M-LMS licenses. Originally allocated for vehicle "
                   "location services under 47 CFR Part 90 Subpart M. Shares spectrum "
                   "with Part 15 unlicensed (ISM) devices.",
        "source": "47 CFR Part 90, Subpart M; FCC Report & Order 02-100",
        "_correction": "Haiku hallucinated 'Maritime Low-Band Mobile Service' at 156-162 MHz. "
                       "Correct: Multilateration Location and Monitoring Service, 902-928 MHz.",
    },
    "BPS": {
        "band_name": "BPS",
        "full_name": "Broadcast Positioning System",
        "aliases": ["Broadcast Positioning System", "NextNav BPS",
                    "Metropolitan Beacon System"],
        "freq_low_mhz": 470.0,
        "freq_high_mhz": 608.0,
        "sub_bands": [],
        "fcc_rule_parts": ["73", "74"],
        "fcc_service": "Broadcast Positioning System",
        "context": "Broadcast Positioning System developed by NextNav, operates in "
                   "UHF TV band (470-608 MHz) using ATSC 3.0 datacasting channels. "
                   "Provides indoor position and altitude determination as a complement "
                   "to GPS. Uses TV broadcast infrastructure for z-axis (altitude) PNT.",
        "source": "FCC ECFS docket 25-110 filings; NextNav FCC applications",
        "_correction": "Haiku confused BPS with BAS (Broadcast Auxiliary Service) "
                       "and returned 450-470 MHz. Correct: 470-608 MHz UHF TV band.",
    },
    "BAS": {
        "band_name": "BAS",
        "full_name": "Broadcast Auxiliary Service",
        "aliases": ["Broadcast Auxiliary Service", "TV BAS", "BAS/ENG"],
        "freq_low_mhz": 2025.0,
        "freq_high_mhz": 2110.0,
        "sub_bands": [
            {"name": "Aural STL/ICR", "freq_low_mhz": 944.0, "freq_high_mhz": 952.0},
            {"name": "TV BAS 2 GHz", "freq_low_mhz": 2025.0, "freq_high_mhz": 2110.0},
            {"name": "TV BAS 7 GHz", "freq_low_mhz": 6875.0, "freq_high_mhz": 7125.0},
            {"name": "TV BAS 13 GHz", "freq_low_mhz": 12700.0, "freq_high_mhz": 13250.0},
        ],
        "fcc_rule_parts": ["74"],
        "fcc_service": "Broadcast Auxiliary Service",
        "context": "BAS provides wireless links for broadcast operations including "
                   "STL (studio-to-transmitter links), TV pickup, intercity relay, and ENG. "
                   "Primary band is 2025-2110 MHz (2 GHz TV BAS). Also allocated 7 GHz "
                   "and 13 GHz bands. All governed by 47 CFR Part 74.",
        "source": "47 CFR Part 74, Subpart F (TV BAS); FCC R&O 12-56",
        "_correction": "Haiku returned 13.875-14.35 MHz (HF fixed). "
                       "Correct primary BAS band: 2025-2110 MHz.",
    },
    "ENG": {
        "band_name": "ENG",
        "full_name": "Electronic News Gathering",
        "aliases": ["Electronic News Gathering", "ENG/BAS", "TV pickup"],
        "freq_low_mhz": 2025.0,
        "freq_high_mhz": 2110.0,
        "sub_bands": [
            {"name": "ENG/BAS 2 GHz", "freq_low_mhz": 2025.0, "freq_high_mhz": 2110.0},
            {"name": "ENG/BAS 7 GHz", "freq_low_mhz": 6875.0, "freq_high_mhz": 7125.0},
        ],
        "fcc_rule_parts": ["74"],
        "fcc_service": "TV Broadcast Auxiliary Service (ENG)",
        "context": "ENG is a type of BAS operation under Part 74 for news gathering. "
                   "Uses the same bands as BAS: primarily 2025-2110 MHz (2 GHz) and "
                   "6875-7125 MHz (7 GHz). Mobile wireless cameras and portable transmitters "
                   "for live TV news broadcasts.",
        "source": "47 CFR Part 74, Subpart F",
        "_correction": "Haiku said 1435-1445 MHz (aeronautical telemetry). "
                       "Correct: ENG uses BAS bands, primarily 2025-2110 MHz.",
    },
    "STL": {
        "band_name": "STL",
        "full_name": "Studio-to-Transmitter Link",
        "aliases": ["Studio-to-Transmitter Link", "Aural STL", "FM STL"],
        "freq_low_mhz": 944.0,
        "freq_high_mhz": 952.0,
        "sub_bands": [
            {"name": "Aural STL Band", "freq_low_mhz": 944.0, "freq_high_mhz": 952.0},
        ],
        "fcc_rule_parts": ["74"],
        "fcc_service": "Aural Broadcast Auxiliary Service",
        "context": "STL links carry audio from broadcast studios to transmitter sites. "
                   "Primary band is 944-952 MHz under Part 74. Used by AM and FM "
                   "radio stations for reliable studio-to-tower audio feeds.",
        "source": "47 CFR Part 74.502; Part 74 Subpart E",
        "_correction": "Haiku said 950-952 MHz. Corrected low end to 944 MHz (full STL band).",
    },
    "GPS L1": {
        "band_name": "GPS L1",
        "full_name": "GPS L1 Civil Signal",
        "aliases": ["GPS L1", "L1 C/A", "GPS L1 C/A", "1575.42 MHz"],
        "freq_low_mhz": 1563.42,
        "freq_high_mhz": 1587.42,
        "sub_bands": [
            {"name": "L1 carrier", "freq_low_mhz": 1575.42, "freq_high_mhz": 1575.42},
        ],
        "fcc_rule_parts": ["25"],
        "fcc_service": "Radionavigation-Satellite Service",
        "context": "GPS L1 signal centered at 1575.42 MHz with ~24 MHz allocated "
                   "bandwidth (1563.42-1587.42 MHz). Carries the C/A code for civilian "
                   "GPS and the P(Y) code for military use. Primary GPS signal for "
                   "consumer positioning.",
        "source": "47 CFR 2.106; ITU Radio Regulations RNSS allocation",
        "_correction": "Haiku returned carrier-only (1575.42 MHz = 0 bandwidth). "
                       "Corrected to allocated bandwidth 1563.42-1587.42 MHz.",
    },
    "WCS": {
        "band_name": "WCS",
        "full_name": "Wireless Communications Service",
        "aliases": ["Wireless Communications Service", "WCS"],
        "freq_low_mhz": 2305.0,
        "freq_high_mhz": 2360.0,
        "sub_bands": [
            {"name": "WCS Block A", "freq_low_mhz": 2305.0, "freq_high_mhz": 2310.0},
            {"name": "WCS Block B", "freq_low_mhz": 2310.0, "freq_high_mhz": 2315.0},
            {"name": "WCS Block C", "freq_low_mhz": 2315.0, "freq_high_mhz": 2320.0},
            {"name": "WCS Block D", "freq_low_mhz": 2345.0, "freq_high_mhz": 2350.0},
            {"name": "SDARS/WCS gap", "freq_low_mhz": 2320.0, "freq_high_mhz": 2345.0},
        ],
        "fcc_rule_parts": ["27"],
        "fcc_service": "Wireless Communications Service",
        "context": "WCS spectrum flanks the SDARS (2320-2345 MHz) allocation. "
                   "Lower WCS: 2305-2320 MHz; Upper WCS: 2345-2360 MHz. "
                   "AT&T holds most WCS licenses. Subject to extensive interference "
                   "protection rules due to adjacency with SDARS (Sirius XM).",
        "source": "47 CFR Part 27, Subpart L; FCC R&O 07-293",
        "_correction": "Haiku said 2305-2315 MHz (missing upper WCS band 2345-2360 MHz). "
                       "Corrected to full 2305-2360 MHz range including SDARS gap.",
    },
    "DAB": {
        "band_name": "DAB",
        "full_name": "Digital Audio Broadcasting",
        "aliases": ["Digital Audio Broadcasting", "HD Radio", "IBOC",
                    "In-Band On-Channel"],
        "freq_low_mhz": 88.0,
        "freq_high_mhz": 108.0,
        "sub_bands": [
            {"name": "HD Radio FM (IBOC)", "freq_low_mhz": 88.0, "freq_high_mhz": 108.0},
            {"name": "HD Radio AM (IBOC)", "freq_low_mhz": 0.535, "freq_high_mhz": 1.705},
            {"name": "L-band DAB (ITU, not deployed US)",
             "freq_low_mhz": 1452.0, "freq_high_mhz": 1492.0},
        ],
        "fcc_rule_parts": ["73"],
        "fcc_service": "FM/AM Broadcast (digital)",
        "context": "In the US, DAB is implemented as HD Radio (IBOC) operating "
                   "in-band/in-channel within existing FM (88-108 MHz) and AM "
                   "(535-1705 kHz) broadcast bands. The ITU L-band DAB allocation "
                   "(1452-1492 MHz, Eureka-147) was never deployed in the US.",
        "source": "47 CFR Part 73; FCC IBOC authorization (R&O 02-286)",
        "_correction": "Haiku returned L-band 1452-1492 MHz (ITU/European DAB). "
                       "In US FCC context, DAB = HD Radio/IBOC in FM 88-108 MHz.",
    },
}


def main():
    with open(SEED_PATH) as f:
        seeds = json.load(f)

    corrections_applied = 0
    for i, seed in enumerate(seeds):
        name = seed.get("band_name", "")
        if name in CORRECTIONS:
            correction = CORRECTIONS[name]
            # Preserve the validation info, add correction note
            old_validation = seed.get("_validation", {})
            seeds[i] = correction
            seeds[i]["_validation"] = old_validation
            seeds[i]["_validation"]["corrected"] = True
            seeds[i]["_validation"]["correction_note"] = correction.get("_correction", "")
            corrections_applied += 1
            print(f"CORRECTED: {name}")
            print(f"  Old: {seed.get('freq_low_mhz')}-{seed.get('freq_high_mhz')} MHz "
                  f"({seed.get('full_name', 'N/A')})")
            print(f"  New: {correction['freq_low_mhz']}-{correction['freq_high_mhz']} MHz "
                  f"({correction['full_name']})")

    # Write corrected file
    with open(SEED_PATH, "w") as f:
        json.dump(seeds, f, indent=2)

    print(f"\nApplied {corrections_applied} corrections to {SEED_PATH}")

    # Summary of remaining flags
    remaining_flags = []
    for seed in seeds:
        v = seed.get("_validation", {})
        flags = v.get("flags", [])
        if flags and not v.get("corrected"):
            remaining_flags.append((seed["band_name"], flags))

    if remaining_flags:
        print(f"\nRemaining flagged entries ({len(remaining_flags)}):")
        for name, flags in remaining_flags:
            print(f"  {name}: {', '.join(flags)}")
    else:
        print("\nNo remaining flags — all entries validated or corrected.")


if __name__ == "__main__":
    main()
