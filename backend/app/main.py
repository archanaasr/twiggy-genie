import re
from contextlib import asynccontextmanager
from fastapi import FastAPI, Header
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from app import core
from mcp_server import mcp

mcp_app = mcp.streamable_http_app()

@asynccontextmanager
async def lifespan(_):
    async with mcp.session_manager.run():
        yield

app = FastAPI(title="Twiggy Genie", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"], allow_methods=["GET", "POST", "OPTIONS"], allow_headers=["*"])

@app.exception_handler(core.Err)
def on_err(_, e): return JSONResponse({"detail": str(e)}, e.code)

class Profile(BaseModel):
    diet: str = "veg"
    allergens: list[str] = Field(default_factory=list)
    city: str = "Bengaluru"
    budget: int = Field(500, ge=1)

class Item(BaseModel):
    dish_id: str
    quantity: int = Field(1, ge=-50, le=50)

class Msg(BaseModel):
    message: str = Field(max_length=500)

def t(authorization: str) -> str: return authorization.removeprefix("Bearer ")

@app.get("/health")
def health(): return {"status": "ok"}

@app.post("/api/eval/token")
def token(p: Profile): return {"token": core.new_user(**p.model_dump())}

@app.get("/api/restaurants")
def search(q: str = "", cuisine: str = "", veg: bool = False, max_price: int | None = None, city: str = "", authorization: str = Header("")):
    return core.search_restaurants(t(authorization), q, cuisine, veg, max_price, city=city)

@app.get("/api/restaurants/{rid}")
def menu(rid: str, authorization: str = Header("")): return core.get_menu(t(authorization), rid)

@app.get("/api/cart")
def cart(authorization: str = Header("")): return core.view_cart(t(authorization))

@app.post("/api/cart")
def add(i: Item, authorization: str = Header("")): return core.add_to_cart(t(authorization), i.dish_id, i.quantity)

# Rule-based agent using the same core functions as the MCP tools.
LAST: dict[str, dict] = {}
NUM = {"one": 1, "two": 2, "three": 3, "four": 4}

@app.post("/api/chat")
def chat(m: Msg, authorization: str = Header("")):
    tk, s, trace = t(authorization), m.message.lower().strip(), []
    core.user(tk)
    mem = LAST.setdefault(tk, {})
    def call(f, *a, **k):
        trace.append(f.__name__)
        return f(tk, *a, **k)
    def preview(high=False):
        p = call(core.preview_order, high)
        mem["cid"] = p["confirmation_id"]
        return "Preview: " + ", ".join(f"{x['quantity']} × {x['name']}" for x in p["items"]) + f". Total ₹{p['total']}. Reply yes to order."
    try:
        named = [d for d in core.D.values() if d["name"].lower() in s]
        if s in ("yes", "yes please", "confirm"):
            if mem.get("cid"):
                o = call(core.place_order, mem.pop("cid")); mem["oid"] = o["order_id"]
                reply = f"Order {o['order_id']} is placed."
            else: reply = "There is no preview waiting. Say checkout first."
        elif "confirm large" in s: reply = preview(True)
        elif "cancel" in s or "track" in s:
            if not mem.get("oid"): reply = "You have no order yet."
            else:
                o = call(core.cancel_order if "cancel" in s else core.track_order, mem["oid"])
                reply = f"{o['order_id']}: {o['status']}"
        elif "checkout" in s or "place order" in s:
            try: reply = preview()
            except core.Err as e:
                reply = str(e).split(". Ask")[0] + ". Say 'confirm large' to continue." if e.code == 409 else str(e)
        elif (q := re.search(r"make it (\d+|one|two|three|four)", s)) and mem.get("dish"):
            want = int(NUM.get(q[1], q[1]))
            have = core.user(tk)["cart"].get(mem["dish"], 0)
            call(core.add_to_cart, mem["dish"], want - have); mem.pop("cid", None)
            reply = f"Updated to {want}. Say checkout when ready."
        elif s.startswith("add ") and named:
            call(core.add_to_cart, named[0]["id"]); mem["dish"] = named[0]["id"]; mem.pop("cid", None)
            reply = f"Added {named[0]['name']}. Say 'make it two' or 'checkout'."
        else:
            price = re.search(r"(?:under|below)\s*₹?\s*(\d+)", s)
            mins = re.search(r"(\d+)\s*min", s)
            cuisine = next((r["cuisine"] for r in core.R.values() if r["cuisine"].lower() in s), "")
            word = next((w for w in ("pizza", "biryani", "dosa", "noodles", "paneer") if w in s), "")
            if "dessert" in s: cuisine = "Desserts"
            spicy, veg = "spicy" in s, bool(re.search(r"(?<!non[- ])\bveg", s))
            if not any((price, mins, cuisine, word, spicy, veg, re.search(r"food|dinner|lunch|restaurant|budget", s))):
                reply = "What are you craving: a cuisine, a dish or a price limit?"
            else:
                limit = int(price[1]) if price else (200 if "budget" in s else None)
                found = call(core.search_restaurants, word, cuisine, veg, limit, 0, int(mins[1]) if mins else None, spicy)
                lines = [f"{d['name']} (₹{d['price']}, {d['eta']} min) at {r['name']}" + ("" if r["is_open"] else " [closed]") for r in found for d in r["dishes"]]
                reply = "Try: " + "; ".join(lines[:4]) + ". Say 'add <dish>'." if lines else "No safe match. Try a wider price, time or cuisine."
    except core.Err as e:
        reply = str(e)
    return {"reply": reply, "tools": trace, "cart": core.view_cart(tk)}

app.mount("/", mcp_app)
