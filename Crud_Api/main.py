from fastapi import FastAPI
from contextlib import asynccontextmanager
from routes.tasks import router
from database import init_db

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await init_db()
    yield
    # Shutdown

app = FastAPI(lifespan=lifespan)

@app.get("/")
async def root():
    return {"message": "Welcome to CRUD API", "docs_url": "/docs"}

app.include_router(router)