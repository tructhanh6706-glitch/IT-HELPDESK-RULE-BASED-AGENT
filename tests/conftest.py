from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import pytest
from services.kb_loader import load_knowledge_base

@pytest.fixture(scope="session")
def project_root():
    return ROOT

@pytest.fixture(scope="session")
def kb():
    return load_knowledge_base(ROOT)
