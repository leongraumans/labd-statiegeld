import os
import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest

# Settings are read at import time, so the environment must be prepared before importing the app.
API_KEY = "test-api-key-0123456789"
os.environ["API_KEY"] = API_KEY
os.environ["ADMIN_USERNAME"] = ""
os.environ["ADMIN_PASSWORD"] = ""
os.environ["DATABASE_PATH"] = str(Path(tempfile.mkdtemp()) / "test.db")

from fastapi.testclient import TestClient  # noqa: E402

from statiegeld import openfoodfacts  # noqa: E402
from statiegeld.database import engine  # noqa: E402
from statiegeld.main import app  # noqa: E402
from statiegeld.models import Base  # noqa: E402


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setattr(openfoodfacts, "lookup", lambda _barcode: None)
    Base.metadata.drop_all(engine)
    with TestClient(app, headers={"X-Api-Key": API_KEY}) as test_client:
        yield test_client
