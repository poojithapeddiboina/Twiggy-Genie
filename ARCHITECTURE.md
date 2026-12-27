# 🏗️ Twiggy Genie — System Architecture

## Overview

Twiggy Genie is an AI-powered food ordering assistant built using React, FastAPI, Google Gemini, PostgreSQL, and the Model Context Protocol (MCP).

It enables users to discover restaurants, explore menus, manage carts, preview orders, and place orders through an explicit confirmation workflow.

## System Architecture

```text
                    User
                     |
                     v
              React + Vite UI
                     |
                     | HTTPS + JWT Bearer Token
                     v
              FastAPI Backend
                     |
          +----------+----------+
          |          |          |
          v          v          v
       Auth      Commerce    Gemini AI
                  Services     Agent
          |          |          |
          |     +----+----+     |
          |     |         |     |
          |     v         v     v
          |  Restaurant  Cart  MCP Bridge
          |  & Menu      Service    |
          |  Search                 | Streamable HTTP
          |                        v
          |                  MCP Server
          |                        |
          +------------------------+
                                   |
                                   v
                              PostgreSQL
```

## Main Components

### 1. Frontend

- Built with React.js and Vite.
- Provides the conversational food ordering interface.
- Displays restaurant search results and menu information.
- Shows cart contents, order previews, and MCP tool activity.
- Requires explicit user interaction for order confirmation.

### 2. Backend — FastAPI

- Provides REST APIs for authentication and commerce operations.
- Validates JWT bearer tokens.
- Manages restaurants, menus, carts, and orders.
- Enforces dietary, allergen, budget, and order-confirmation rules.

### 3. Gemini AI Agent

- Processes natural-language food requests.
- Selects relevant MCP tools based on user intent.
- Uses tool results to generate conversational responses.
- Follows backend-enforced safety restrictions.

### 4. MCP Integration

Twiggy Genie uses the Model Context Protocol with Streamable HTTP transport.

The MCP bridge connects the Gemini agent to the authenticated MCP server.

Available tools:

1. `search_restaurants`
2. `get_menu`
3. `add_to_cart`
4. `view_cart`
5. `clear_cart`
6. `preview_order`
7. `place_order`
8. `track_order`
9. `cancel_order`

Order placement and cancellation through the AI assistant are restricted. Order placement is handled through the application's explicit confirmation interface.

### 5. Database

PostgreSQL stores application data using SQLAlchemy ORM.

Main entities:

- Users
- Restaurants
- Dishes
- Carts
- Cart items
- Orders
- Order confirmations

The production database is hosted on Neon PostgreSQL.

## Data Ownership and Authentication

- Every cart and order belongs to a specific `user_id`.
- Authenticated requests resolve the user through JWT bearer authentication.
- Cart and order operations verify ownership.
- MCP requests use authenticated user context.
- Order confirmation records are associated with the user, cart, cart fingerprint, and expiration time.

## Order Safety Workflow

1. The user adds dishes to the cart.
2. The backend validates dietary preferences, allergens, budget, and restaurant availability.
3. The user requests an order preview.
4. The backend creates a unique confirmation ID linked to the current cart snapshot.
5. The preview expires after 10 minutes.
6. The user reviews the order and explicitly confirms through the application.
7. The backend validates ownership, expiry, single-use state, cart fingerprint, and confirmation requirements.
8. Orders above ₹2,000 require additional confirmation.
9. The backend creates the order only after successful validation.

The AI assistant cannot independently bypass the application's confirmation workflow.

## Dietary and Prompt Injection Guardrails

- Vegetarian users are restricted to vegetarian dishes.
- Jain preferences require Jain-friendly dishes.
- Allergen checks are performed by backend validation.
- Budget restrictions are enforced by backend logic.
- Restaurant descriptions and menu content are treated as untrusted input.
- Security-critical checks are enforced in backend code rather than relying only on AI instructions.

## Deployment Architecture

| Component | Platform |
|---|---|
| Frontend | Vercel |
| Backend API and MCP Server | Render |
| Production Database | Neon PostgreSQL |
| Source Code | GitHub |

## Design Trade-offs and Future Improvements

- SQLAlchemy `create_all` is used for the starter project; Alembic migrations would improve schema version management.
- The JSON dataset is used as the canonical seed source.
- Distance-based ETA calculation can be added in a future iteration.
- The order lifecycle simulator can be expanded with realistic delivery status transitions.
- Conversation history and persistent sessions can be added to improve multi-turn context handling.

---

**Twiggy Genie — Smart Food Ordering Through AI.**
