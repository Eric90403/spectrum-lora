"""Source 5: FARS ITU allocations from /tmp/itu_allocations.js."""

import json
import re
from bs4 import BeautifulSoup


FILEPATH = "/tmp/itu_allocations.js"


def _strip_html(html: str) -> str:
    if not html:
        return ""
    soup = BeautifulSoup(html, "html.parser")
    return soup.get_text(separator=" ", strip=True)


def _extract_footnotes(text: str) -> list[str]:
    return list(set(re.findall(
        r"\b(5\.\d+[A-Z]?|US\d+[A-Z]?|NG\d+[A-Z]?)\b", text
    )))


def extract() -> list[dict]:
    """Parse FARS ITU allocation data for all 3 regions."""
    with open(FILEPATH, "r", encoding="utf-8") as f:
        content = f.read()

    # File has: var itu_allocations=[];\nitu_allocations=[{...},...];
    idx = content.find('itu_allocations=[{')
    if idx == -1:
        raise ValueError("Could not find itu_allocations=[{ in JS file")
    bracket_start = content.index('[', idx)
    depth = 0
    for i in range(bracket_start, len(content)):
        if content[i] == '[':
            depth += 1
        elif content[i] == ']':
            depth -= 1
            if depth == 0:
                bracket_end = i + 1
                break
    else:
        raise ValueError("Could not find matching ] for itu_allocations array")

    data = json.loads(content[bracket_start:bracket_end])
    bands = []

    for entry in data:
        region = int(entry.get("region", 0))
        khz_min = float(entry.get("khzmin", 0))
        khz_max = float(entry.get("khzmax", 0))
        primary = entry.get("primaryuse", "")
        secondary = entry.get("secondaryuse", "")
        footnotes_html = entry.get("footnotes", "")

        freq_low_mhz = khz_min / 1000.0
        freq_high_mhz = khz_max / 1000.0

        services = []
        for field in [primary, secondary]:
            if not field:
                continue
            svc = re.sub(r"\b(5\.\d+[A-Z]?)\b", "", field).strip()
            if svc and svc != "(Not allocated)":
                services.append(svc)

        all_footnotes = set()
        for field in [primary, secondary]:
            all_footnotes.update(re.findall(r"\b(5\.\d+[A-Z]?)\b", field or ""))
        all_footnotes.update(_extract_footnotes(_strip_html(footnotes_html)))

        band_name = f"{khz_min}-{khz_max} kHz" if khz_max < 30000 else \
                    f"{freq_low_mhz}-{freq_high_mhz} MHz"

        bands.append({
            "band_name": band_name,
            "aliases": [],
            "freq_low_mhz": freq_low_mhz,
            "freq_high_mhz": freq_high_mhz,
            "freq_unit": "MHz",
            "allocation_type": "international",
            "services": services,
            "fcc_rule_parts": [],
            "itu_region": region,
            "footnotes": sorted(all_footnotes),
            "source": "fars_itu",
            "source_authority": "ITU Radio Regulations (FARS/IEEE GRSS)",
            "context_notes": f"ITU Region {region}. Primary: {primary}",
            "confidence": "authoritative",
        })

    return bands


if __name__ == "__main__":
    bands = extract()
    print(f"Extracted {len(bands)} ITU allocation entries from FARS")
    # Show region breakdown
    by_region = {}
    for b in bands:
        r = b["itu_region"]
        by_region[r] = by_region.get(r, 0) + 1
    print(f"By region: {by_region}")
    for b in bands[:3]:
        print(json.dumps(b, indent=2))
