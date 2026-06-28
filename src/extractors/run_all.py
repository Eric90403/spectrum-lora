"""Orchestrator: run all 9 source extractors and merge to all_bands.json."""

import json
import os
import sys
import time

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def run_extractor(name: str, module_path: str) -> list[dict]:
    """Import and run a single extractor, returning its band list."""
    print(f"\n{'='*60}")
    print(f"Running extractor: {name}")
    print(f"{'='*60}")
    start = time.time()
    try:
        mod = __import__(module_path, fromlist=["extract"])
        bands = mod.extract()
        elapsed = time.time() - start
        print(f"  -> {len(bands)} bands extracted in {elapsed:.1f}s")
        return bands
    except Exception as e:
        elapsed = time.time() - start
        print(f"  -> FAILED after {elapsed:.1f}s: {e}")
        import traceback
        traceback.print_exc()
        return []


def merge_bands(all_bands: list[dict]) -> list[dict]:
    """Deduplicate bands by frequency range (within 1% tolerance).

    Prefers authoritative sources. Merges aliases across sources.
    """
    # Priority: higher = preferred
    SOURCE_PRIORITY = {
        "itu_chapter4_excel": 5,
        "fars_usfcc": 4,
        "fars_itu": 4,
        "neo4j_official_band": 3,
        "nrarfcn_3gpp": 3,
        "pycraf_ra769": 3,
        "ecfs_corpus_25110": 2,
        "radioing_ieee": 1,
        "ahsystems_ieee": 1,
    }

    # Group by approximate frequency range
    groups: dict[str, list[dict]] = {}
    for band in all_bands:
        low = band["freq_low_mhz"]
        high = band["freq_high_mhz"]
        if low == 0 and high == 0:
            # Named-only bands get their own group by name
            key = f"name:{band['band_name'].lower()}"
        else:
            # Round to 3 decimal places for grouping
            key = f"freq:{round(low, 3)}:{round(high, 3)}"
        groups.setdefault(key, []).append(band)

    merged = []
    for key, group in groups.items():
        if len(group) == 1:
            merged.append(group[0])
            continue

        # Sort by priority (highest first)
        group.sort(
            key=lambda b: SOURCE_PRIORITY.get(b["source"], 0),
            reverse=True,
        )

        # Take the highest-priority entry as base
        best = group[0].copy()

        # Merge aliases from all sources
        all_aliases = set()
        for b in group:
            all_aliases.add(b["band_name"])
            all_aliases.update(b.get("aliases", []))
        all_aliases.discard(best["band_name"])
        best["aliases"] = sorted(all_aliases)

        # Merge services
        all_services = set()
        for b in group:
            all_services.update(b.get("services", []))
        best["services"] = sorted(all_services)

        # Merge footnotes
        all_footnotes = set()
        for b in group:
            all_footnotes.update(b.get("footnotes", []))
        best["footnotes"] = sorted(all_footnotes)

        # Merge rule parts
        all_rp = set()
        for b in group:
            all_rp.update(b.get("fcc_rule_parts", []))
        best["fcc_rule_parts"] = sorted(all_rp)

        # Track contributing sources
        sources = [b["source"] for b in group]
        best["context_notes"] = f"Merged from {len(group)} sources: {', '.join(sources)}"

        merged.append(best)

    return merged


def main():
    """Run all extractors and produce merged output."""
    extractors = [
        ("Neo4j OfficialBand (FCC 47 CFR 2.106)", "src.extractors.neo4j_official"),
        ("nrarfcn 3GPP NR bands", "src.extractors.nrarfcn_3gpp"),
        ("radioing.com + A.H. Systems (IEEE/ITU)", "src.extractors.radioing_ieee"),
        ("FARS US FCC allocations", "src.extractors.fars_fcc"),
        ("FARS ITU allocations", "src.extractors.fars_itu"),
        ("pycraf RA.769 radio astronomy", "src.extractors.pycraf_ra769"),
        ("ECFS corpus (docket 25-110)", "src.extractors.ecfs_corpus"),
        ("ITU Chapter 4 Excel", "src.extractors.itu_excel"),
    ]

    all_bands = []
    source_counts = {}

    for name, module in extractors:
        bands = run_extractor(name, module)
        source_counts[name] = len(bands)
        all_bands.extend(bands)

    print(f"\n{'='*60}")
    print(f"TOTAL RAW BANDS: {len(all_bands)}")
    print(f"{'='*60}")
    for name, count in source_counts.items():
        print(f"  {name}: {count}")

    # Merge
    print(f"\nMerging (dedup by frequency range)...")
    merged = merge_bands(all_bands)
    print(f"After merge: {len(merged)} unique band entries")

    # Write output
    output_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__)))), "data", "structured")
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "all_bands.json")

    with open(output_path, "w") as f:
        json.dump(merged, f, indent=2)

    print(f"\nWritten to: {output_path}")
    print(f"File size: {os.path.getsize(output_path) / 1024:.1f} KB")

    # Summary stats
    with_freq = [b for b in merged if b["freq_low_mhz"] > 0]
    named_only = [b for b in merged if b["freq_low_mhz"] == 0]
    authoritative = [b for b in merged if b["confidence"] == "authoritative"]
    print(f"\nSummary:")
    print(f"  With frequency data: {len(with_freq)}")
    print(f"  Named-only (no freq): {len(named_only)}")
    print(f"  Authoritative confidence: {len(authoritative)}")


if __name__ == "__main__":
    main()
