"""
Main ingestion orchestrator. Runs all source scripts and reports results.
Each source fails independently — one failure does not stop the others.

Usage:
    python -m ingestion.run_ingestion
    python -m ingestion.run_ingestion --sources fred
"""

import argparse
import logging
import sys
from typing import Callable

from ingestion.sources import fred

logger = logging.getLogger(__name__)

SOURCES: dict[str, Callable[[], dict[str, int]]] = {
    "fred": fred.run,
    # Additional sources added here as they are built:
    # "census": census.run,
    # "redfin": redfin.run,
    # "zillow": zillow.run,
    # "cook_county": cook_county.run,
    # "chicago_portal": chicago_portal.run,
    # "hud": hud.run,
}


def main(sources: list[str] | None = None) -> int:
    targets = sources if sources else list(SOURCES.keys())
    unknown = [s for s in targets if s not in SOURCES]
    if unknown:
        logger.error("Unknown sources: %s. Available: %s", unknown, list(SOURCES.keys()))
        return 1

    all_results: dict[str, dict[str, int]] = {}
    failed_sources: list[str] = []

    for source_name in targets:
        logger.info("=== Ingesting: %s ===", source_name)
        try:
            results = SOURCES[source_name]()
            all_results[source_name] = results
            if any(v == 0 for v in results.values()):
                failed_sources.append(source_name)
        except Exception as exc:
            logger.error("Source %s raised an unhandled exception: %s", source_name, exc)
            failed_sources.append(source_name)

    logger.info("=== Ingestion Summary ===")
    for source_name, results in all_results.items():
        status = "✓" if source_name not in failed_sources else "✗"
        logger.info("  %s %s: %s", status, source_name, results)

    if failed_sources:
        logger.warning("Sources with failures: %s", failed_sources)
        return 1

    logger.info("All sources ingested successfully.")
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    parser = argparse.ArgumentParser(description="Run data ingestion pipeline")
    parser.add_argument(
        "--sources",
        nargs="+",
        help="Specific sources to run (default: all). E.g. --sources fred census",
    )
    args = parser.parse_args()

    sys.exit(main(sources=args.sources))
