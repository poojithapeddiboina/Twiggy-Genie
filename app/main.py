from contextlib import asynccontextmanager
from fastapi import FastAPI

from app.database import Base, engine
from app.routers import auth, eval, commerce, chat
from app.mcp.server import mcp, mcp_app
from fastapi.middleware.cors import CORSMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    async with mcp.session_manager.run():
        yield


app = FastAPI(
    title="Twiggy Genie Commerce API",
    version="0.1.0",
    description="Initial commerce backend for the India AI Open Round 2 challenge.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "https://twiggy-genie-ten-phi.vercel.app",
    "https://twiggy-genie-8r2mjzxgs-twiggy-genie13.vercel.app"
],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(eval.router)
app.include_router(commerce.router)
app.include_router(chat.router)


@app.get("/health")
def health():
    return {"status": "ok"}


app.mount("/mcp", mcp_app)
