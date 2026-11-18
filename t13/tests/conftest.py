"""Make the `t13` package importable when pytest is run from the t13/ folder."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
