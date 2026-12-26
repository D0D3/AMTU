#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Point d'entrée d'AMTU."""
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))


def main():
    logging.basicConfig(level=logging.INFO,
                        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    from config import CONFIG_DIR, LOGS_DIR
    from web.window import run

    for directory in (CONFIG_DIR, LOGS_DIR):
        directory.mkdir(exist_ok=True)
    run()


if __name__ == "__main__":
    main()
