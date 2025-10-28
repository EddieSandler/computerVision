#!/usr/bin/env python3
import argparse
import sys
from pathlib import Path
from loguru import logger

# Ensure local imports work when running directly
sys.path.append(str(Path(__file__).parent))

from runtime.pipeline import Pipeline, PipelineContext
from profiles.demo_login import get_steps


def main():
    parser = argparse.ArgumentParser(description="Run UI automation pipeline.")
    parser.add_argument("--dry-run", action="store_true", help="Do not send real input")
    parser.add_argument("--debug", action="store_true", help="Enable debug logs/visuals")
    args = parser.parse_args()

    logger.remove()
    logger.add(sys.stdout, level="DEBUG" if args.debug else "INFO")

    ctx = PipelineContext(dry_run=args.dry_run, debug=args.debug)
    steps = get_steps()
    pipeline = Pipeline(context=ctx)
    logger.info("Starting pipeline with {} steps (dry_run={}, debug={})", len(steps), args.dry_run, args.debug)
    pipeline.run(steps)
    logger.info("Done.")


if __name__ == "__main__":
    main()