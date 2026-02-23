import os
import sys
from pathlib import Path

# Ensure repo root is on sys.path so `import backend.*` works when running pytest.
REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

# Also export PYTHONPATH for any subprocesses (not strictly needed for current tests).
os.environ.setdefault("PYTHONPATH", str(REPO_ROOT))
