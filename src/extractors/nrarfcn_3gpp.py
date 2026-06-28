"""Source 2: 3GPP NR band definitions via nrarfcn package."""

import json
import nrarfcn as nr


# All valid NR band numbers (n1..n104, n255..n263)
NR_BAND_CANDIDATES = list(range(1, 105)) + list(range(255, 264))


def extract() -> list[dict]:
    """Extract all NR bands from nrarfcn."""
    bands = []
    for i in NR_BAND_CANDIDATES:
        band_id = f"n{i}"
        try:
            freq_range = nr.get_frequency_range(band_id)
            duplex_mode = nr.get_duplex_mode(band_id)
        except Exception:
            continue

        dl_low, dl_high = freq_range
        bands.append({
            "band_name": f"NR Band {band_id}",
            "aliases": [band_id, f"3GPP Band {band_id}", f"NR {band_id}",
                        f"5G NR Band {i}"],
            "freq_low_mhz": float(dl_low),
            "freq_high_mhz": float(dl_high),
            "freq_unit": "MHz",
            "allocation_type": "non-federal",
            "services": [f"5G NR ({duplex_mode})"],
            "fcc_rule_parts": [],
            "itu_region": 0,  # global standard
            "footnotes": [],
            "source": "nrarfcn_3gpp",
            "source_authority": "3GPP TS 38.104",
            "context_notes": f"Duplex mode: {duplex_mode}. "
                             f"DL range: {dl_low}-{dl_high} MHz",
            "confidence": "authoritative",
        })

    return bands


if __name__ == "__main__":
    bands = extract()
    print(f"Extracted {len(bands)} NR bands from nrarfcn")
    for b in bands[:3]:
        print(json.dumps(b, indent=2))
