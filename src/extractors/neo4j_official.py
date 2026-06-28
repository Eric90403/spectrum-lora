"""Source 1: OfficialBand graph from ecfs-neo4j (FCC 47 CFR 2.106)."""

import json
import subprocess
import re
import csv
import io


def run_cypher(query: str) -> str:
    """Run Cypher via docker exec and return stdout."""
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


def _parse_list(val: str) -> list[str]:
    """Parse a Cypher list string like '["a", "b"]' to a Python list."""
    val = val.strip()
    if val in ("[]", "NULL", "null", ""):
        return []
    return re.findall(r'"([^"]*)"', val)


def _parse_scalar(val: str):
    """Parse a scalar value from cypher-shell output."""
    val = val.strip()
    if val in ("NULL", "null"):
        return None
    if val.startswith('"') and val.endswith('"'):
        return val[1:-1]
    try:
        return float(val)
    except ValueError:
        return val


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
        elif ch in ('[',):
            depth += 1
            current.append(ch)
        elif ch in (']',):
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


def extract() -> list[dict]:
    """Extract all OfficialBand entries with services, rule parts, footnotes."""
    query = """
    MATCH (ob:OfficialBand)-[:ALLOCATED_TO]->(svc:AllocationService)
    OPTIONAL MATCH (ob)-[:GOVERNED_BY]->(rp:FCCRulePart)
    OPTIONAL MATCH (ob)-[:REFERENCES]->(fn:Footnote)
    WITH ob,
         collect(DISTINCT svc.name) AS services,
         collect(DISTINCT rp.part_number) AS rule_parts,
         collect(DISTINCT fn.code) AS footnotes
    RETURN ob.range_text AS range_text,
           ob.freq_low_mhz AS freq_low_mhz,
           ob.freq_high_mhz AS freq_high_mhz,
           ob.federal_allocation AS federal_alloc,
           ob.non_federal_allocation AS nonfed_alloc,
           services,
           rule_parts,
           footnotes
    """
    raw = run_cypher(query)
    lines = raw.strip().split("\n")
    if len(lines) < 2:
        return []

    # First line is header
    header = _split_cypher_row(lines[0])
    header = [h.strip() for h in header]

    bands = []
    for line in lines[1:]:
        if not line.strip():
            continue
        values = _split_cypher_row(line)
        if len(values) < len(header):
            continue

        record = dict(zip(header, values))

        range_text = _parse_scalar(record.get("range_text", ""))
        freq_low = _parse_scalar(record.get("freq_low_mhz", "0"))
        freq_high = _parse_scalar(record.get("freq_high_mhz", "0"))
        services = _parse_list(record.get("services", "[]"))
        rule_parts = _parse_list(record.get("rule_parts", "[]"))
        footnotes = _parse_list(record.get("footnotes", "[]"))
        fed_alloc = _parse_list(record.get("federal_alloc", "[]"))
        nonfed_alloc = _parse_list(record.get("nonfed_alloc", "[]"))

        alloc_type = "unknown"
        if fed_alloc and nonfed_alloc:
            alloc_type = "shared"
        elif fed_alloc:
            alloc_type = "federal"
        elif nonfed_alloc:
            alloc_type = "non-federal"

        bands.append({
            "band_name": range_text or "",
            "aliases": [],
            "freq_low_mhz": float(freq_low) if freq_low else 0.0,
            "freq_high_mhz": float(freq_high) if freq_high else 0.0,
            "freq_unit": "MHz",
            "allocation_type": alloc_type,
            "services": services,
            "fcc_rule_parts": rule_parts,
            "itu_region": 2,
            "footnotes": footnotes,
            "source": "neo4j_official_band",
            "source_authority": "FCC 47 CFR 2.106",
            "context_notes": f"Federal: {', '.join(fed_alloc)}; Non-Federal: {', '.join(nonfed_alloc)}",
            "confidence": "authoritative",
        })

    return bands


if __name__ == "__main__":
    bands = extract()
    print(f"Extracted {len(bands)} OfficialBand entries from Neo4j")
    for b in bands[:3]:
        print(json.dumps(b, indent=2))
