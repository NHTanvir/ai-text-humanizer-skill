"""Lets `python3 path/to/ai_text_humanizer` work from a copied skill folder, without an install."""

import sys
from pathlib import Path

if not __package__:
    sys.path[0] = str(Path(__file__).resolve().parent.parent)

from ai_text_humanizer.cli import main

if __name__ == "__main__":
    sys.exit(main())
