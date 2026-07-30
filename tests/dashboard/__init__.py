# dashboard/app.py is a top-level script, not part of the `src` package, so the
# dashboard directory has to be importable before `import app` works. Doing it
# here keeps the path hack in one place for every test in this package.
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "dashboard"))
