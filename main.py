#!/usr/bin/env python3
import argparse
from dotenv import load_dotenv

load_dotenv()

from src.core.scheduler import run

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Restaurant reservation sniper")
    parser.add_argument(
        "--config",
        default="config/search.yaml",
        help="Path to search config (default: config/search.yaml)",
    )
    args = parser.parse_args()
    run(args.config)
