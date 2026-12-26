# Architecture and demonstration scope

The browser-based Next.js application communicates with FastAPI over JSON. A session token is created from a user food profile and sent as a Bearer token on protected requests. FastAPI and the Streamable HTTP MCP server call the shared `app/core.py` functions. The sample catalogue is loaded from `data/sample.json`.

## Shared core responsibilities

- Apply diet and allergen exclusions before showing dishes.
- Filter by city, cuisine, vegetarian choice, price, preparation estimate and spice preference.
- Enforce one restaurant per cart and a quantity cap.
- Reject adding dishes from closed restaurants.
- Require a preview and a valid, expiring confirmation token before simulated checkout.
- Restrict order lookup/cancellation to the session that created the order.

## Data and trust boundaries

`data/sample.json` contains fictional demo restaurants and dishes. Do not treat the data as live availability, verified ratings, actual menus or delivery estimates. Do not use this demo to take real payments or fulfil orders.

## Components

- `frontend/app/page.tsx`: single-page discovery, profile, assistant and cart experience.
- `frontend/app/globals.css`: responsive visual system and component styling.
- `backend/app/main.py`: REST endpoints, CORS and MCP mount.
- `backend/app/core.py`: session, catalogue, filtering, cart and simulated order logic.
- `backend/mcp_server.py`: eight MCP tools delegating to the shared core.
- `backend/tests/test_api.py`: automated API/core/MCP flow tests.

## Current implementation status

The rule-based assistant is not an LLM. Data is in-memory and resets on backend restart. No live restaurant provider, payment gateway, production database, authentication provider or deployment infrastructure is connected.
