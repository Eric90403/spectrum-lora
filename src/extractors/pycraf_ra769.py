"""Source 6: ITU-R RA.769 radio astronomy protection bands via pycraf."""

import json


def extract() -> list[dict]:
    """Extract radio astronomy protection band limits from pycraf."""
    from pycraf import protection
    import astropy.units as u

    table = protection.ra769_limits()
    bands = []

    for row in table:
        freq_mhz = float(row["frequency"].to(u.MHz).value)
        bandwidth_mhz = float(row["bandwidth"].to(u.MHz).value)

        # RA.769 gives center frequency + bandwidth
        freq_low = freq_mhz - bandwidth_mhz / 2.0
        freq_high = freq_mhz + bandwidth_mhz / 2.0

        bands.append({
            "band_name": f"RAS {freq_mhz} MHz",
            "aliases": [f"Radio Astronomy {freq_mhz} MHz",
                        f"RA.769 {freq_mhz} MHz"],
            "freq_low_mhz": round(freq_low, 6),
            "freq_high_mhz": round(freq_high, 6),
            "freq_unit": "MHz",
            "allocation_type": "federal",
            "services": ["RADIO ASTRONOMY"],
            "fcc_rule_parts": [],
            "itu_region": 0,  # global
            "footnotes": [],
            "source": "pycraf_ra769",
            "source_authority": "ITU-R RA.769 (radio astronomy protection)",
            "context_notes": (
                f"Center freq: {freq_mhz} MHz, BW: {bandwidth_mhz} MHz. "
                f"Protection limit: {row['Plim']} dBW"
            ),
            "confidence": "authoritative",
        })

    return bands


if __name__ == "__main__":
    bands = extract()
    print(f"Extracted {len(bands)} radio astronomy bands from pycraf RA.769")
    for b in bands:
        print(json.dumps(b, indent=2))
