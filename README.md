# Twiggy Genie — Backend Starter

Initial FastAPI + PostgreSQL commerce backend for India AI Open Round 2.

## What is included
- PostgreSQL SQLAlchemy models for users, restaurants, dishes, carts, orders and confirmations.
- Signup/login with JWT bearer authentication.
- Required `POST /api/eval/token` endpoint that creates a fresh test user.
- Dataset seeder preserving the supplied restaurant and dish IDs.
- Restaurant/menu/cart/order endpoints.
- Server-side diet and allergen checks.
- One-time, user-bound, 10-minute order confirmation IDs.

## Setup
1. Copy `.env.example` to `.env` and set a strong `JWT_SECRET`.
2. Start PostgreSQL: `docker compose up -d db`
3. Create and activate a virtual environment.
4. Install: `pip install -r requirements.txt`
5. Copy the supplied `restaurants.json` and `dishes.json` into `dataset/`.
6. Seed: `python -m scripts.seed_data`
7. Run: `uvicorn app.main:app --reload`

API docs: http://localhost:8000/docs

## Evaluation token
`POST /api/eval/token`
```json
{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}
```
Response: `{"token":"..."}`. Send it on subsequent API calls as `Authorization: Bearer <token>`.

## Current limitations / next steps
- This is the initial commerce API, not the completed challenge submission.
- MCP Streamable HTTP server and its eight required MCP tools are the next implementation stage.
- ETA currently needs user address coordinates and a distance-based travel-time policy.
- Add Alembic migrations, stronger automated tests, rate limiting and production secrets management before deployment.
- Gemini is configured through environment variables; agent integration comes after MCP tools are implemented.

## Safety notes
Restaurant descriptions are untrusted data. Do not pass them as system instructions to Gemini. The backend guardrails are authoritative. Never commit `.env` or API keys.
