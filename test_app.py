import pathlib, tempfile
from fastapi.testclient import TestClient
import app
app.hs = app.llm = None
app.STATE = pathlib.Path(tempfile.mkdtemp()) / "s.json"
t = TestClient(app.app)
def ask(who):
    return t.post("/api/chat", json={"customer_id": who, "message": "sync is pending"}).json()
assert ask("sunitha")["fix_id"] == "queue", "failed fixes must be skipped"
assert ask("ravi")["fix_id"] == "relogin"
t.post("/api/feedback", json={"customer_id": "sunitha", "fix_id": "queue", "worked": True})
assert ask("ravi")["fix_id"] == "queue", "a colleague's working fix must come first"
print("All tests passed")
