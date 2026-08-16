from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from .auth import decode_token
from .config import get_settings
from .database import Base, engine
from .routers import auth, demo, payments, query, webhooks
from .ws_manager import manager

settings = get_settings()

# For this demo project, tables are created automatically on startup so the
# app runs with zero setup against the default SQLite database. Point
# DATABASE_URL at Postgres and run real migrations (Alembic) for production.
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Stripe Ops Console API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(payments.router)
app.include_router(webhooks.router)
app.include_router(demo.router)
app.include_router(query.router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.websocket("/ws/payments")
async def payments_ws(websocket: WebSocket, token: str):
    user_id = decode_token(token)
    if not user_id:
        await websocket.close(code=4401)
        return

    await manager.connect(user_id, websocket)
    try:
        while True:
            # We don't expect inbound messages, but keep the socket alive
            # and drain anything the client sends (e.g. ping frames).
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(user_id, websocket)
