import json, secrets, time
from pathlib import Path

DB = json.loads((Path(__file__).parents[2] / "data/sample.json").read_text())
R = {r["id"]: r for r in DB["restaurants"]}
D = {d["id"]: d for d in DB["dishes"]}
USERS, CONFIRMS, ORDERS = {}, {}, {}
STAGES = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]

class Err(Exception):
    def __init__(self, msg, code=400):
        super().__init__(msg); self.code = code

def new_user(diet="veg", allergens=(), city="Bengaluru", budget=500):
    if diet not in ("veg", "jain", "eggetarian", "nonveg"): raise Err("Unsupported diet")
    token = secrets.token_urlsafe(24)
    USERS[token] = dict(diet=diet, allergens=[a.strip().lower() for a in allergens], city=city, budget=budget, cart={})
    return token

def user(token):
    if token not in USERS: raise Err("Unknown or missing token", 401)
    return USERS[token]

def safe(d, u):
    diet, v = u["diet"], d["veg_type"]
    if diet == "veg" and v != "veg": return False
    if diet == "jain" and not (v == "veg" and d["jain_friendly"]): return False
    if diet == "eggetarian" and v == "nonveg": return False
    return not set(u["allergens"]) & set(d["allergens"])

def eta(d): return d["prep_minutes"] + R[d["restaurant_id"]]["km"] * 4

def search_restaurants(t, q="", cuisine="", veg=False, max_price=None, min_rating=0, max_eta=None, spicy=False, city=""):
    u, out = user(t), []
    for r in R.values():
        if r["city"].lower() != (city or u["city"]).lower() or r["rating"] < min_rating: continue
        if cuisine and cuisine.lower() != r["cuisine"].lower(): continue
        dishes = [dict(d, eta=eta(d)) for d in D.values() if d["restaurant_id"] == r["id"] and safe(d, u)
                  and (not veg or d["veg_type"] == "veg") and (not max_price or d["price"] <= max_price)
                  and (not max_eta or eta(d) <= max_eta) and (not spicy or d["spice"] >= 2)]
        if q and q.lower() not in (r["name"] + r["area"] + r["cuisine"]).lower():
            dishes = [d for d in dishes if q.lower() in d["name"].lower()]
        if dishes: out.append(dict(r, dishes=dishes))
    return out

def get_menu(t, restaurant_id):
    if restaurant_id not in R: raise Err("Restaurant not found", 404)
    u = user(t)
    return dict(R[restaurant_id], dishes=[dict(d, eta=eta(d)) for d in D.values() if d["restaurant_id"] == restaurant_id and safe(d, u)])

def view_cart(t):
    items = [dict(dish_id=i, name=D[i]["name"], quantity=n, subtotal=D[i]["price"] * n) for i, n in user(t)["cart"].items()]
    return dict(items=items, total=sum(x["subtotal"] for x in items))

def add_to_cart(t, dish_id, quantity=1):
    """quantity is added; negative values reduce or remove."""
    u, d = user(t), D.get(dish_id)
    if not d: raise Err("Dish not found", 404)
    n = u["cart"].get(dish_id, 0) + quantity
    if quantity > 0:
        if not R[d["restaurant_id"]]["is_open"]: raise Err("Restaurant is closed", 409)
        if not safe(d, u): raise Err("Dish conflicts with your diet or allergens")
        if any(D[i]["restaurant_id"] != d["restaurant_id"] for i in u["cart"]): raise Err("Cart has another restaurant; remove those items first", 409)
        if n > 50: raise Err("Quantity limit is 50")
    if n > 0: u["cart"][dish_id] = n
    else: u["cart"].pop(dish_id, None)
    for k in [k for k, c in CONFIRMS.items() if c["token"] == t]: del CONFIRMS[k]
    return view_cart(t)

def preview_order(t, confirm_high_amount=False):
    cart, u = view_cart(t), user(t)
    if not cart["items"]: raise Err("Cart is empty")
    limit = min(u["budget"], 2000)
    if cart["total"] > limit and not confirm_high_amount:
        raise Err(f"Total ₹{cart['total']} is above ₹{limit}. Ask the user, then preview with confirm_high_amount=true", 409)
    cid = secrets.token_urlsafe(12)
    CONFIRMS[cid] = dict(token=t, items=dict(u["cart"]), total=cart["total"], expires=time.time() + 600)
    return dict(confirmation_id=cid, expires_in_seconds=600, **cart)

def place_order(t, confirmation_id):
    user(t)
    c = CONFIRMS.get(confirmation_id)
    if not c or c["token"] != t or c["expires"] < time.time(): raise Err("Invalid or expired confirmation")
    if any(not R[D[i]["restaurant_id"]]["is_open"] for i in c["items"]): raise Err("Restaurant is closed", 409)
    del CONFIRMS[confirmation_id]
    oid = "TG-" + secrets.token_hex(4).upper()
    ORDERS[oid] = dict(token=t, total=c["total"], at=time.time(), cancelled=False)
    USERS[t]["cart"] = {}
    return track_order(t, oid)

def track_order(t, order_id):
    o = ORDERS.get(order_id)
    if not o or o["token"] != t: raise Err("Order not found", 404)
    status = "CANCELLED" if o["cancelled"] else STAGES[min(int((time.time() - o["at"]) // 20), 4)]
    return dict(order_id=order_id, status=status, total=o["total"])

def cancel_order(t, order_id):
    if track_order(t, order_id)["status"] not in STAGES[:2]: raise Err("Order can no longer be cancelled", 409)
    ORDERS[order_id]["cancelled"] = True
    return track_order(t, order_id)
