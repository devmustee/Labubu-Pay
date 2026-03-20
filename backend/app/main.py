from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db import Base, engine
from app.routes import api_router
from app.webhooks import webhook_router

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Labubu Pay API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(api_router)
app.include_router(webhook_router)


@app.get("/health")
def health():
    return {"status": "ok"}
