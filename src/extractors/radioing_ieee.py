"""Sources 3+8: IEEE/ITU band designations from radioing.com and A.H. Systems."""

import json
import re
import requests
from bs4 import BeautifulSoup


URLS = {
    "radioing": "https://www.radioing.com/eengineer/bands.html",
    "ahsystems": "https://www.ahsystems.com/resources/application-notes/frequency-band-designations",
}


def _parse_freq(text: str) -> tuple[float, float]:
    """Parse frequency text like '1-2 GHz' into (low_mhz, high_mhz)."""
    text = text.strip().replace("\xa0", " ").replace(",", "")

    # Determine unit multiplier
    multiplier = 1.0  # default MHz
    text_lower = text.lower()
    if "ghz" in text_lower:
        multiplier = 1000.0
    elif "khz" in text_lower:
        multiplier = 0.001
    elif "thz" in text_lower:
        multiplier = 1_000_000.0
    elif "hz" in text_lower and "mhz" not in text_lower:
        multiplier = 0.000001

    # Remove unit text
    clean = re.sub(r"[a-zA-Z]+", "", text).strip()
    # Find numeric range
    nums = re.findall(r"[\d.]+", clean)
    if len(nums) >= 2:
        return float(nums[0]) * multiplier, float(nums[1]) * multiplier
    elif len(nums) == 1:
        val = float(nums[0]) * multiplier
        return val, val
    return 0.0, 0.0


def _scrape_radioing() -> list[dict]:
    """Scrape radar/IEEE band designations from radioing.com."""
    try:
        resp = requests.get(URLS["radioing"], timeout=30)
        resp.raise_for_status()
    except Exception as e:
        print(f"Warning: Could not fetch radioing.com: {e}")
        return []

    soup = BeautifulSoup(resp.text, "html.parser")
    bands = []

    # Find tables with band data
    for table in soup.find_all("table"):
        rows = table.find_all("tr")
        for row in rows:
            cells = row.find_all(["td", "th"])
            if len(cells) < 2:
                continue
            cell_texts = [c.get_text(strip=True) for c in cells]
            # Look for rows with band designation + frequency
            name = cell_texts[0]
            if not name or name.lower() in ("band", "designation", "band designation"):
                continue
            freq_text = cell_texts[1] if len(cells) > 1 else ""
            if not freq_text or not any(c.isdigit() for c in freq_text):
                continue
            low, high = _parse_freq(freq_text)
            if low == 0 and high == 0:
                continue

            bands.append({
                "band_name": name,
                "aliases": [],
                "freq_low_mhz": low,
                "freq_high_mhz": high,
                "freq_unit": "MHz",
                "allocation_type": "designation",
                "services": [],
                "fcc_rule_parts": [],
                "itu_region": 0,
                "footnotes": [],
                "source": "radioing_ieee",
                "source_authority": "IEEE 521-2002 / ITU",
                "context_notes": f"Band designation from radioing.com",
                "confidence": "reference",
            })

    return bands


def _scrape_ahsystems() -> list[dict]:
    """Scrape band designations from A.H. Systems."""
    try:
        resp = requests.get(URLS["ahsystems"], timeout=30)
        resp.raise_for_status()
    except Exception as e:
        print(f"Warning: Could not fetch ahsystems.com: {e}")
        return []

    soup = BeautifulSoup(resp.text, "html.parser")
    bands = []

    for table in soup.find_all("table"):
        rows = table.find_all("tr")
        for row in rows:
            cells = row.find_all(["td", "th"])
            if len(cells) < 2:
                continue
            cell_texts = [c.get_text(strip=True) for c in cells]
            name = cell_texts[0]
            if not name or name.lower() in ("band", "designation", "frequency range",
                                             "band designation"):
                continue
            freq_text = cell_texts[1] if len(cells) > 1 else ""
            if not freq_text or not any(c.isdigit() for c in freq_text):
                continue
            low, high = _parse_freq(freq_text)
            if low == 0 and high == 0:
                continue

            # Check for application/usage in later columns
            usage = cell_texts[2] if len(cells) > 2 else ""

            bands.append({
                "band_name": name,
                "aliases": [],
                "freq_low_mhz": low,
                "freq_high_mhz": high,
                "freq_unit": "MHz",
                "allocation_type": "designation",
                "services": [usage] if usage else [],
                "fcc_rule_parts": [],
                "itu_region": 0,
                "footnotes": [],
                "source": "ahsystems_ieee",
                "source_authority": "IEEE 521-2002 / ITU / Common designations",
                "context_notes": f"Band designation from A.H. Systems",
                "confidence": "reference",
            })

    return bands


def extract() -> list[dict]:
    """Extract band designations from both web sources."""
    radioing = _scrape_radioing()
    ahsystems = _scrape_ahsystems()
    # Combine, dedup by name
    seen = set()
    combined = []
    for b in radioing + ahsystems:
        key = b["band_name"].lower().strip()
        if key not in seen:
            seen.add(key)
            combined.append(b)
    return combined


if __name__ == "__main__":
    bands = extract()
    print(f"Extracted {len(bands)} band designations from web sources")
    for b in bands[:5]:
        print(json.dumps(b, indent=2))
