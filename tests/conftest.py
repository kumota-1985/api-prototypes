import pytest
from fastapi.testclient import TestClient
from app.main import app

@pytest.fixture
def client():
    """FastAPIのTestClientをインメモリ実行用フィクスチャとして提供します。"""
    with TestClient(app) as test_client:
        yield test_client
