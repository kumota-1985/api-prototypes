from fastapi.testclient import TestClient
from app.main import app
import io

client = TestClient(app)
files = {"file": ("invoice.txt", io.BytesIO(b"data"), "text/plain")}
data = {"schema_keys": ""}
response = client.post("/json-extractor/extract", files=files, data=data)
print("Status Code:", response.status_code)
print("Response JSON:", response.json())
