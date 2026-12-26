# 🧞 Twiggy Genie — Acko India Build Challenge Demo

**Tagline:** Your cravings. Our magic. One delicious journey.

Twiggy Genie is a food discovery and conversational ordering *demonstration application*. It combines a Next.js frontend, a FastAPI REST API, a rule-based food assistant, and an MCP server that exposes the same commerce operations as tools.

> **Important demo disclosure:** Restaurant and dish records in `data/sample.json` are fictional sample data. This project does not connect to restaurant partners, live availability, delivery providers, payment gateways, or real ordering systems. Checkout creates a simulated in-memory demo order only. The assistant is rule-based; it is not an LLM-powered agent.

## Features

- Responsive, colourful food-tech landing page and restaurant discovery UI.
- Search by restaurant, area, cuisine and dish; cuisine, vegetarian and price filters.
- Dietary profiles (vegetarian, Jain, eggetarian and non-vegetarian) and allergen exclusions.
- Restaurant menu expansion, favourites saved in browser local storage, and cart quantity controls.
- Rule-based conversational assistant for supported food searches, cart updates, checkout preview, confirmation, tracking and cancellation.
- FastAPI endpoints with Pydantic request validation and CORS for local development.
- Streamable HTTP MCP server with restaurant, menu, cart and simulated order tools.
- Cart/order guardrails: diet/allergen filtering, closed-restaurant checks, single-restaurant cart, quantity limit, budget confirmation and expiring single-use checkout confirmation.

## Technology

- Frontend: Next.js 15, React 19, TypeScript, CSS.
- Backend: Python, FastAPI, Pydantic, Uvicorn.
- Tool interface: MCP Python SDK (Streamable HTTP).
- Sample catalogue: JSON.

## Requirements

- Windows 10/11 or another OS.
- Python 3.10 or newer (Python 3.11 recommended).
- Node.js 20 or newer and npm.
- Internet access for first-time dependency installation.

## Run on Windows (PowerShell)

Open **two terminals** from the extracted `TWIGGY_GENIE` folder.

### Terminal 1 — Backend

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Backend health check: http://127.0.0.1:8000/health  
Interactive API docs: http://127.0.0.1:8000/docs

### Terminal 2 — Frontend

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:3000.

To create a production frontend build:

```powershell
npm run build
npm start
```

## Environment configuration

The frontend defaults to `http://localhost:8000`. To change it, copy `frontend/.env.example` to `frontend/.env.local` and set `NEXT_PUBLIC_API_URL` to the backend base URL. Restart Next.js after changing environment variables.

No API key is required. The assistant currently uses deterministic rule-based intent handling, not a third-party LLM.

## REST API

All endpoints except `/health` require the `Authorization: Bearer <token>` header after a profile token is created.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/api/eval/token` | Create a demo user/profile token |
| GET | `/api/restaurants` | Search restaurants and menus |
| GET | `/api/restaurants/{rid}` | Get a diet-filtered menu |
| GET | `/api/cart` | View cart |
| POST | `/api/cart` | Add/remove a dish quantity |
| POST | `/api/chat` | Send a message to the rule-based assistant |

Example token request:

```powershell
$profile = @{ diet = 'veg'; allergens = @('nuts'); city = 'Bengaluru'; budget = 500 } | ConvertTo-Json
$session = Invoke-RestMethod -Method Post http://127.0.0.1:8000/api/eval/token -ContentType 'application/json' -Body $profile
$token = $session.token
Invoke-RestMethod http://127.0.0.1:8000/api/restaurants -Headers @{ Authorization = "Bearer $token" }
```

## Using the API from Swagger UI

Open http://127.0.0.1:8000/docs. Protected endpoints require a profile token; calling them with an empty `authorization` header returns `401 Unknown or missing token`. This is expected and does not mean the API is down.

1. Expand `POST /api/eval/token`, click **Try it out**, and submit a profile such as:

   ```json
   {
     "diet": "veg",
     "allergens": [],
     "city": "Bengaluru",
     "budget": 500
   }
   ```

2. Copy the `token` string from the response body.
3. Expand a protected endpoint such as `GET /api/restaurants`, click **Try it out**, and enter `Bearer <token>` in its `authorization` header field. Replace `<token>` with the copied value.
4. Click **Execute**. The endpoint should now return the authenticated user's filtered results.

The REST API currently exposes health, token, restaurant search/menu, cart, and chat routes. Order preview, placement, tracking, and cancellation are available through the conversational assistant and MCP tools; there is no separate REST order-history endpoint in this demo.

## MCP integration

The MCP server is mounted at `/mcp` and uses Streamable HTTP. In an MCP-compatible inspector, configure the URL as `http://127.0.0.1:8000/mcp` and pass `Authorization: Bearer <token>`.

Tools exposed:

- `search_restaurants`
- `get_menu`
- `add_to_cart`
- `view_cart`
- `preview_order`
- `place_order`
- `track_order`
- `cancel_order`

The MCP tools and REST/chat backend share `backend/app/core.py`, so the same dietary, allergen, cart and checkout rules apply. `place_order` requires a valid confirmation ID created by `preview_order`.

## Assistant supported intents

The rule-based assistant recognises supported cuisine/dish/vegetarian/spicy/price/time searches, adding a named dish, changing a remembered dish quantity, checkout preview, confirmation, tracking and cancellation. It does not call an LLM and does not support arbitrary natural-language reasoning. Unsupported requests should receive a clarification prompt.

## Tests

From `backend` after installing requirements:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

The included tests exercise diet/allergen/closed-store guardrails, checkout confirmation invalidation, chat flow and MCP tool listing/calling. Also verify manually in the browser: profile changes, restaurant filters, menu expansion, favourites, cart updates and assistant prompts.

## Architecture

```text
Browser (Next.js)
    | REST / JSON + Bearer session token
    v
FastAPI (backend/app/main.py) ---- MCP Streamable HTTP (/mcp)
    |                                  |
    +--------------+-------------------+
                   v
          Shared commerce core
          (backend/app/core.py)
                   |
             sample.json
```

## Known limitations / honest submission notes

- The catalogue is fictional sample data, not an official restaurant dataset or live restaurant feed.
- The assistant is rule-based, not a generative AI/LLM agent.
- Users, carts, confirmations and orders are stored in process memory; a backend restart clears them.
- Login, persistent database storage, real addresses, payments, partner APIs, deployment and production monitoring are not included.
- Order progression is simulated for demonstration purposes.
- The visual interface uses CSS illustration/emoji treatments; no restaurant photography is bundled.

Do not represent the demo as accepting real orders or payments.
