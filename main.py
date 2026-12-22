from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from core.db import create_db
from routers import auth, explore, call, wallet, host, earnings, safety, random_connect

app = FastAPI(title="Dost API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    create_db()


app.include_router(auth.router)
app.include_router(explore.router)
app.include_router(call.router)
app.include_router(wallet.router)
app.include_router(host.router)
app.include_router(earnings.router)
app.include_router(safety.router)
app.include_router(random_connect.router)


@app.get("/health")
def health():
    return {"status": "ok"}
