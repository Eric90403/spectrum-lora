"""Source 4: FARS US FCC allocations from /tmp/usfcc_allocations.js."""

import json
import re
from bs4 import BeautifulSoup


FILEPATH = "/tmp/usfcc_allocations.js"


def _strip_html(html: str) -> str:
    """Strip HTML tags, return plain text."""
    if not html:
        return ""
    soup = BeautifulSoup(html, "html.parser")
    return soup.get_text(separator=" ", strip=True)


def _extract_footnotes(html: str) -> list[str]:
    """Extract footnote codes like 5.53, US18, NG143 from HTML."""
    text = _strip_html(html)
    # Match standard ITU/US/NG footnote patterns
    codes = re.findall(r"\b(5\.\d+[A-Z]?|US\d+[A-Z]?|NG\d+[A-Z]?)\b", text)
    return list(set(codes))


def extract() -> list[dict]:
    """Parse FARS US FCC allocation data."""
    with open(FILEPATH, "r", encoding="utf-8") as f:
        content = f.read()

    # File has: var usfcc_allocations=[];\nusfcc_allocations=[{...},...];
    # Find the second assignment (the one with actual data)
    # Strategy: find 'usfcc_allocations=[{' and extract from '[' to matching ']'
    idx = content.find('usfcc_allocations=[{')
    if idx == -1:
        raise ValueError("Could not find usfcc_allocations=[{ in JS file")
    bracket_start = content.index('[', idx)
    # Find matching close bracket by counting depth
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
        raise ValueError("Could not find matching ] for usfcc_allocations array")

    data = json.loads(content[bracket_start:bracket_end])
    bands = []

    for entry in data:
        region = entry.get("region", "")
        khz_min = float(entry.get("khzmin", 0))
        khz_max = float(entry.get("khzmax", 0))
        primary = entry.get("primaryuse", "")
        secondary = entry.get("secondaryuse", "")
        footnotes_html = entry.get("footnotes", "")

        # Convert kHz to MHz
        freq_low_mhz = khz_min / 1000.0
        freq_high_mhz = khz_max / 1000.0

        # Region 4 = Federal, Region 5 = Non-Federal
        alloc_type = "federal" if region == "4" else "non-federal"

        # Parse services from primaryuse and secondaryuse
        # Format: "SERVICE1  footnote1  footnote2"
        services = []
        for field in [primary, secondary]:
            if not field:
                continue
            # Extract service names (uppercase words, excluding footnotes)
            svc = re.sub(r"\b(5\.\d+[A-Z]?|US\d+[A-Z]?|NG\d+[A-Z]?)\b", "", field)
            svc = svc.strip()
            if svc and svc != "(Not Allocated)":
                services.append(svc)

        # Extract footnotes from primary/secondary/footnotes fields
        all_footnotes = set()
        for field in [primary, secondary]:
            all_footnotes.update(re.findall(
                r"\b(5\.\d+[A-Z]?|US\d+[A-Z]?|NG\d+[A-Z]?)\b", field or ""
            ))
        all_footnotes.update(_extract_footnotes(footnotes_html))

        band_name = f"{khz_min}-{khz_max} kHz" if khz_max < 30000 else \
                    f"{freq_low_mhz}-{freq_high_mhz} MHz"

        bands.append({
            "band_name": band_name,
            "aliases": [],
            "freq_low_mhz": freq_low_mhz,
            "freq_high_mhz": freq_high_mhz,
            "freq_unit": "MHz",
            "allocation_type": alloc_type,
            "services": services,
            "fcc_rule_parts": [],
            "itu_region": 2,
            "footnotes": sorted(all_footnotes),
            "source": "fars_usfcc",
            "source_authority": "FCC Table of Frequency Allocations (FARS/IEEE GRSS)",
            "context_notes": f"Primary: {primary}; Secondary: {secondary}",
            "confidence": "authoritative",
        })

    return bands


if __name__ == "__main__":
    bands = extract()
    print(f"Extracted {len(bands)} US FCC allocation entries from FARS")
    for b in bands[:3]:
        print(json.dumps(b, indent=2))
