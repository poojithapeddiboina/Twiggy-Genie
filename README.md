# 🍽️ Twiggy Genie — AI-Powered Food Ordering Assistant

**Order Food from Any AI Assistant, over MCP.**

Twiggy Genie is an AI-powered food ordering assistant that helps users discover restaurants, explore menus, manage carts, preview orders, and place orders through natural-language conversations.

It uses the **Model Context Protocol (MCP)** to connect AI assistants with food commerce tools.

## ✨ Features

- **AI Food Assistant:** Natural-language food ordering using Google Gemini.
- **Restaurant Discovery:** Search restaurants by city, cuisine, rating, and preferences.
- **Menu Exploration:** Browse dishes with prices, ratings, preparation times, and allergen information.
- **Smart Cart Management:** Add, view, and clear cart items.
- **Order Preview:** Review order details and total price before confirmation.
- **Secure Order Confirmation:** Orders require explicit user confirmation through the application interface.
- **Dietary Guardrails:** Supports vegetarian preferences, Jain requirements, and allergen restrictions.
- **Budget Awareness:** Helps users find food within their budget.
- **Prompt Injection Protection:** Treats restaurant and menu content as untrusted data.
- **Order Tracking:** Check order status and cancellation options.

## 🛠️ Tech Stack

| Component | Technology |
|---|---|
| Frontend | React.js, Vite |
| Backend | Python, FastAPI |
| Database | PostgreSQL, SQLAlchemy |
| AI Integration | Google Gemini |
| AI Tool Connectivity | MCP (Streamable HTTP) |
| Authentication | JWT Bearer Authentication |

## 🔧 MCP Tools

Twiggy Genie exposes nine MCP tools:

1. `search_restaurants`
2. `get_menu`
3. `add_to_cart`
4. `view_cart`
5. `clear_cart`
6. `preview_order`
7. `place_order`
8. `track_order`
9. `cancel_order`

**MCP endpoint:** `/mcp`

Order placement and cancellation through the MCP assistant are restricted. Order placement requires the application's explicit confirmation interface.

## 🏗️ Project Structure

```text
Twiggy-Genie/
├── app/
│   ├── agent/
│   ├── mcp/
│   ├── routers/
│   ├── services/
│   ├── main.py
│   └── database.py
├── dataset/
│   ├── restaurants.json
│   ├── dishes.json
│   └── intents.json
├── frontend/
│   └── src/
├── scripts/
├── tests/
├── ARCHITECTURE.md
├── requirements.txt
└── docker-compose.yml
```

## 🚀 Setup Instructions

### 1. Clone the repository

```bash
git clone https://github.com/poojithapeddiboina/Twiggy-Genie.git
cd Twiggy-Genie
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Copy `.env.example` to `.env` and configure the required database, authentication, and Gemini settings.

Never commit your `.env` file or API keys.

### 5. Start PostgreSQL

```bash
docker compose up -d db
```

### 6. Seed the database

```bash
python -m scripts.seed_data
```

### 7. Start the backend

```bash
python -m uvicorn app.main:app --host 127.0.0.1 --port 8020
```

API documentation: `http://127.0.0.1:8020/docs`

### 8. Start the frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local frontend URL shown in the terminal (usually `http://localhost:5173`).

## 🧪 Testing

Run backend tests:

```bash
python -m pytest tests -v
```

**Latest test result:** 37 passed, 1 deprecation warning.

Build the frontend:

```bash
cd frontend
npm run build
```

Run the evaluation script:

```bash
python scripts/evaluate_agent.py --all
```

The evaluation script is designed to evaluate 40 ordering scenarios.

## 🔐 Safety and Order Confirmation

- User authentication is protected using JWT.
- Dietary preferences and allergen restrictions are checked by backend guardrails.
- Restaurant descriptions and menu data are treated as untrusted input.
- Orders require explicit user confirmation through the application interface.
- Orders above ₹2,000 require additional confirmation.
- Order previews expire after 10 minutes.
- Cart changes invalidate the previous order preview.
- Confirmation IDs are user-specific and single-use.
- API keys and secrets must remain in environment variables.

## 🎯 Project Goal

To make food ordering easier through AI assistants by combining natural-language interaction, MCP-based tool connectivity, secure commerce APIs, and user-controlled order confirmation.

## 👩‍💻 Author

**Poojitha Peddiboina**

GitHub: [@poojithapeddiboina](https://github.com/poojithapeddiboina)

---

**Twiggy Genie — Smart Food Ordering Through AI.**
