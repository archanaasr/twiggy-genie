import pytest
from fastapi.testclient import TestClient
from app import core
from app.main import app

def test_guardrails_and_order_flow():
    t = core.new_user("veg", ["nuts"], budget=500)
    for bad in ("D3", "D5", "D10"):  # non-veg, allergen, closed
        with pytest.raises(core.Err): core.add_to_cart(t, bad)
    with pytest.raises(core.Err): core.place_order(t, "fake")
    core.add_to_cart(t, "D1")
    old = core.preview_order(t)["confirmation_id"]
    core.add_to_cart(t, "D1", 9)
    with pytest.raises(core.Err): core.place_order(t, old)
    with pytest.raises(core.Err): core.preview_order(t)

def test_chat_and_mcp():
    with TestClient(app, base_url="http://localhost:8000") as c:
        h = {"Authorization": "Bearer " + c.post("/api/eval/token", json={}).json()["token"]}
        say = lambda m: c.post("/api/chat", json={"message": m}, headers=h).json()
        assert say("yes")["tools"] == []
        assert "Masala Dosa" in say("veg south indian under 300")["reply"]
        say("add masala dosa"); say("make it two")
        assert "₹220" in say("checkout")["reply"]
        assert "placed" in say("yes")["reply"]
        r = c.post("/mcp", headers={**h, "Accept": "application/json, text/event-stream"}, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        assert len(r.json()["result"]["tools"]) == 8
        r = c.post("/mcp", headers={**h, "Accept": "application/json, text/event-stream"}, json={"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "view_cart", "arguments": {}}})
        assert r.json()["result"]["isError"] is False
