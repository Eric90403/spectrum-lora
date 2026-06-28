"""Source 7: ECFS corpus FrequencyBand mentions from docket 25-110."""

import json
import subprocess
import re


def run_cypher(query: str) -> str:
    cmd = [
        "sudo", "docker", "exec", "ecfs-neo4j",
        "cypher-shell", "-u", "neo4j", "-p", "ecfsgraph2026",
        "--format", "plain",
        query,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if result.returncode != 0:
        raise RuntimeError(f"Cypher error: {result.stderr}")
    return result.stdout


def _split_cypher_row(line: str) -> list[str]:
    """Split a cypher-shell plain-format row, respecting brackets and quotes."""
    parts = []
    current = []
    depth = 0
    in_quote = False
    for ch in line:
        if ch == '"' and (not current or current[-1] != '\\'):
            in_quote = not in_quote
            current.append(ch)
        elif ch == '[':
            depth += 1
            current.append(ch)
        elif ch == ']':
            depth -= 1
            current.append(ch)
        elif ch == ',' and depth == 0 and not in_quote:
            parts.append(''.join(current).strip())
            current = []
        else:
            current.append(ch)
    if current:
        parts.append(''.join(current).strip())
    return parts


def _parse_scalar(val: str):
    val = val.strip()
    if val in ("NULL", "null"):
        return None
    if val.startswith('"') and val.endswith('"'):
        return val[1:-1]
    try:
        return float(val)
    except ValueError:
        return val


def _parse_list(val: str) -> list[str]:
    val = val.strip()
    if val in ("[]", "NULL", "null", ""):
        return []
    return re.findall(r'"([^"]*)"', val)


def extract() -> list[dict]:
    """Extract FrequencyBand nodes with evidence text from docket 25-110."""
    # Get distinct band names with freq values and counts
    query = """
    MATCH (fb:FrequencyBand) WHERE '25-110' IN fb.dockets
    WITH DISTINCT fb.name AS name,
         fb.freq_low_mhz AS low,
         fb.freq_high_mhz AS high,
         fb.aliases AS aliases,
         fb.descriptors AS descriptors
    RETURN name, low, high, aliases, descriptors, count(*) AS mentions
    ORDER BY mentions DESC
    """

    # Evidence query — get some evidence text for context
    evidence_query = """
    MATCH (fb:FrequencyBand)<-[:MENTIONS_BAND]-(e)
    WHERE '25-110' IN fb.dockets
    WITH fb.name AS band_name,
         COALESCE(e.claim_text, e.text, e.extracted_quote) AS evidence
    WHERE evidence IS NOT NULL
    RETURN DISTINCT band_name, evidence
    LIMIT 500
    """

    raw = run_cypher(query)
    evidence_raw = run_cypher(evidence_query)

    # Parse evidence into lookup
    evidence_map: dict[str, list[str]] = {}
    ev_lines = evidence_raw.strip().split("\n")
    if len(ev_lines) > 1:
        for line in ev_lines[1:]:
            if not line.strip():
                continue
            parts = _split_cypher_row(line)
            if len(parts) >= 2:
                bn = _parse_scalar(parts[0])
                ev = _parse_scalar(parts[1])
                if bn and ev:
                    evidence_map.setdefault(str(bn), []).append(str(ev))

    # Parse band listing
    lines = raw.strip().split("\n")
    if len(lines) < 2:
        return []

    result = []
    seen_names = set()
    for line in lines[1:]:
        if not line.strip():
            continue
        parts = _split_cypher_row(line)
        if len(parts) < 6:
            continue

        name = _parse_scalar(parts[0])
        low = _parse_scalar(parts[1])
        high = _parse_scalar(parts[2])
        aliases = _parse_list(parts[3])
        descriptors = _parse_list(parts[4])
        mentions = _parse_scalar(parts[5])

        if not name or str(name) in seen_names:
            continue
        seen_names.add(str(name))

        freq_low = float(low) if low is not None else 0.0
        freq_high = float(high) if high is not None else 0.0

        evidence = evidence_map.get(str(name), [])

        result.append({
            "band_name": str(name),
            "aliases": aliases,
            "freq_low_mhz": freq_low,
            "freq_high_mhz": freq_high,
            "freq_unit": "MHz",
            "allocation_type": "regulatory_mention",
            "services": [],
            "fcc_rule_parts": [],
            "itu_region": 2,
            "footnotes": [],
            "source": "ecfs_corpus_25110",
            "source_authority": "FCC ECFS docket 25-110 (PNT/GPS resilience)",
            "context_notes": (
                f"Mentioned {mentions}x in filings. "
                f"Descriptors: {', '.join(descriptors)}. "
                f"Sample evidence: {evidence[0][:200] if evidence else 'N/A'}"
            ),
            "confidence": "corpus_extracted",
        })

    return result


if __name__ == "__main__":
    bands = extract()
    with_freq = [b for b in bands if b["freq_low_mhz"] > 0]
    no_freq = [b for b in bands if b["freq_low_mhz"] == 0]
    print(f"Extracted {len(bands)} FrequencyBand entries from ECFS corpus")
    print(f"  With frequencies: {len(with_freq)}")
    print(f"  Without frequencies (named bands): {len(no_freq)}")
    for b in bands[:5]:
        print(json.dumps(b, indent=2))
