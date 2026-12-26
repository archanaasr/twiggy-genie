"""Streamable HTTP MCP server, mounted at /mcp by app.main. Bearer token per user."""
from typing import Any
from mcp.server.fastmcp import FastMCP, Context
from app import core

mcp = FastMCP("twiggy-genie", stateless_http=True, json_response=True)

def tok(ctx: Context) -> str:
    return ctx.request_context.request.headers.get("authorization", "").removeprefix("Bearer ")

@mcp.tool()
def search_restaurants(ctx: Context, q: str = "", cuisine: str = "", veg: bool = False, max_price: int | None = None, min_rating: float = 0, max_eta: int | None = None, spicy: bool = False, city: str = "") -> list[dict[str, Any]]:
    """Find restaurants with dishes safe for this user."""
    return core.search_restaurants(tok(ctx), q, cuisine, veg, max_price, min_rating, max_eta, spicy, city)

@mcp.tool()
def get_menu(ctx: Context, restaurant_id: str) -> dict[str, Any]:
    """Menu filtered by the user's diet and allergens."""
    return core.get_menu(tok(ctx), restaurant_id)

@mcp.tool()
def add_to_cart(ctx: Context, dish_id: str, quantity: int = 1) -> dict[str, Any]:
    """Add quantity of a dish; negative removes."""
    return core.add_to_cart(tok(ctx), dish_id, quantity)

@mcp.tool()
def view_cart(ctx: Context) -> dict[str, Any]:
    """Current cart."""
    return core.view_cart(tok(ctx))

@mcp.tool()
def preview_order(ctx: Context, confirm_high_amount: bool = False) -> dict[str, Any]:
    """Preview; show it to the user and wait for yes. Returns confirmation_id."""
    return core.preview_order(tok(ctx), confirm_high_amount)

@mcp.tool()
def place_order(ctx: Context, confirmation_id: str) -> dict[str, Any]:
    """Place only after the user approves the preview."""
    return core.place_order(tok(ctx), confirmation_id)

@mcp.tool()
def track_order(ctx: Context, order_id: str) -> dict[str, Any]:
    """Order status."""
    return core.track_order(tok(ctx), order_id)

@mcp.tool()
def cancel_order(ctx: Context, order_id: str) -> dict[str, Any]:
    """Cancel before preparation starts."""
    return core.cancel_order(tok(ctx), order_id)
