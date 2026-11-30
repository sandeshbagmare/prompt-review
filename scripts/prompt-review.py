"""Run the checkout without a packaging/backend dependency."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from prompt_review.cli import main

raise SystemExit(main())
