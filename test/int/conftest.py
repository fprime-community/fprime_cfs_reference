"""conftest.py:

Shared configuration of the integration tests.
"""

import sys
from pathlib import Path

# cfs_support.py is imported by the test modules, whatever the import mode
sys.path.insert(0, str(Path(__file__).resolve().parent))
