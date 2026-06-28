"""Source 9: ITU Chapter 4 Table of Frequency Allocations (Excel)."""

import json
import re
import openpyxl


FILEPATH = "/home/eric/Downloads/4_2021_edition_rev_2023.xlsx"
SHEET = "Table 1"
DATA_START_ROW = 13

# Column indices (1-based) from the plan
COLS = {
    "region1": 1,      # Col A
    "region2": 18,     # Col R
    "region3": 35,     # Col AI
    "federal": 55,     # Col BC
    "nonfederal": 82,  # Col CD
    "rule_part": 106,  # Col DB
}

# Only read the columns we care about (0-indexed for iter_rows)
TARGET_COLS = sorted(set(COLS.values()))


def _parse_cell(value) -> dict | None:
    """Parse a cell like '70-90\\nFIXED\\nMARITIME MOBILE  5.57\\nRadiolocation'.

    Returns {freq_low_khz, freq_high_khz, services, footnotes} or None.
    """
    if not value or not isinstance(value, str):
        return None

    lines = value.strip().split("\n")
    if not lines:
        return None

    # First line should contain frequency range
    first_line = lines[0].strip()
    freq_match = re.match(r"([\d.]+)\s*[-–]\s*([\d.]+)", first_line)
    if not freq_match:
        return None

    freq_low = float(freq_match.group(1))
    freq_high = float(freq_match.group(2))

    services = []
    footnotes = []
    for line in lines[1:]:
        line = line.strip()
        if not line:
            continue
        fns = re.findall(r"\b(5\.\d+[A-Z]?|US\d+[A-Z]?|NG\d+[A-Z]?)\b", line)
        footnotes.extend(fns)
        svc = re.sub(r"\b(5\.\d+[A-Z]?|US\d+[A-Z]?|NG\d+[A-Z]?)\b", "", line).strip()
        if svc and svc not in ("(Not Allocated)", "(Not allocated)"):
            services.append(svc)

    return {
        "freq_low_khz": freq_low,
        "freq_high_khz": freq_high,
        "services": services,
        "footnotes": list(set(footnotes)),
    }


def _parse_rule_parts(value) -> list[str]:
    if not value or not isinstance(value, str):
        return []
    parts = re.findall(r"\((\d+[A-Z]?)\)", value)
    return list(set(parts))


def extract() -> list[dict]:
    """Parse the ITU Chapter 4 Excel allocation table."""
    wb = openpyxl.load_workbook(FILEPATH, read_only=True, data_only=True)
    ws = wb[SHEET]

    # Pre-read only the columns we need for each row, in bulk
    bands = []
    last_rule_parts: list[str] = []
    row_count = 0

    for row in ws.iter_rows(min_row=DATA_START_ROW, values_only=False):
        row_count += 1
        # Extract only the cells we need (columns are 1-indexed, row tuple is 0-indexed)
        cells = {}
        for col_name, col_idx in COLS.items():
            try:
                cells[col_name] = row[col_idx - 1].value
            except IndexError:
                cells[col_name] = None

        # Check rule part column
        rp = _parse_rule_parts(cells["rule_part"])
        if rp:
            last_rule_parts = rp

        # Process each region/table column
        for col_name in ["region1", "region2", "region3", "federal", "nonfederal"]:
            parsed = _parse_cell(cells[col_name])
            if not parsed:
                continue

            freq_low_mhz = parsed["freq_low_khz"] / 1000.0
            freq_high_mhz = parsed["freq_high_khz"] / 1000.0

            if col_name == "federal":
                alloc_type = "federal"
                itu_region = 2
            elif col_name == "nonfederal":
                alloc_type = "non-federal"
                itu_region = 2
            elif col_name == "region1":
                alloc_type = "international"
                itu_region = 1
            elif col_name == "region2":
                alloc_type = "international"
                itu_region = 2
            else:
                alloc_type = "international"
                itu_region = 3

            rule_parts = last_rule_parts if col_name in ("federal", "nonfederal") else []

            band_name = f"{parsed['freq_low_khz']}-{parsed['freq_high_khz']} kHz"
            if parsed["freq_high_khz"] >= 30000:
                band_name = f"{freq_low_mhz}-{freq_high_mhz} MHz"

            bands.append({
                "band_name": band_name,
                "aliases": [],
                "freq_low_mhz": freq_low_mhz,
                "freq_high_mhz": freq_high_mhz,
                "freq_unit": "MHz",
                "allocation_type": alloc_type,
                "services": parsed["services"],
                "fcc_rule_parts": rule_parts,
                "itu_region": itu_region,
                "footnotes": parsed["footnotes"],
                "source": "itu_chapter4_excel",
                "source_authority": "ITU Radio Regulations Chapter 4 (2021 ed, rev 2023)",
                "context_notes": f"From column: {col_name}",
                "confidence": "authoritative",
            })

    wb.close()
    print(f"  Processed {row_count} rows from Excel")
    return bands


if __name__ == "__main__":
    bands = extract()
    print(f"Extracted {len(bands)} entries from ITU Chapter 4 Excel")
    by_source = {}
    for b in bands:
        key = b["context_notes"].split("column: ")[1] if "column:" in b["context_notes"] else "unknown"
        by_source[key] = by_source.get(key, 0) + 1
    print(f"By column: {by_source}")
    for b in bands[:3]:
        print(json.dumps(b, indent=2))
