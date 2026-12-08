from fastapi import APIRouter

from app.store import store

router = APIRouter()


@router.get("/health")
async def health():
    return {"status": "ok"}


@router.post("/reset")
async def reset():
    store.reset()
    return {"status": "reset"}


@router.get("/stats")
async def stats():
    return store.stats()
