# Architecture — Initial Backend

```text
React Genie (later)
       |
       | HTTPS + Bearer JWT
       v
FastAPI Commerce API
  |-- Auth / evaluation token
  |-- Restaurant and menu search
  |-- Cart service
  |-- Guardrail service
  |-- Preview / place / track / cancel
       |
       v
PostgreSQL
  users | restaurants | dishes | carts | cart_items
  orders | order_confirmations
```

## Data ownership
- Every cart and order has a `user_id`.
- Every authenticated request resolves a user from the JWT bearer token.
- Cart and order reads verify ownership.
- Order confirmation records are bound to user, cart, cart fingerprint and expiry.

## Order safety
1. Preview validates the cart and creates a random confirmation ID.
2. The ID expires after 10 minutes and is tied to the current cart snapshot.
3. Place-order checks owner, expiry, single-use state and cart fingerprint.
4. Diet and allergen rules are checked in backend code, not delegated to the LLM.

## Trade-offs
- SQLAlchemy `create_all` is used for the starter; add Alembic migrations before production.
- Dataset JSON is the canonical seed source because it preserves list-valued allergens.
- Distance-based ETA and order lifecycle simulator are pending.
