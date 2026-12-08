from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))
import pytest
from services.knowledge_base_service import load_knowledge_base

@pytest.fixture(scope="session")
def project_root():
    return ROOT

@pytest.fixture(scope="session")
def kb():
    return load_knowledge_base(ROOT)
