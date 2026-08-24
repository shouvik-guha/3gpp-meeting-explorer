from contextlib import asynccontextmanager
import asyncio
from fastapi import FastAPI, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from .db import init_db, SessionLocal, Meeting, TDoc, SyncRun
from .crawler.sync import run_sync
from .scheduler import start_scheduler, stop_scheduler

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    start_scheduler(run_sync)
    asyncio.create_task(run_sync())
    yield
    stop_scheduler()

app = FastAPI(title="3GPP Explorer API", version="0.3.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "3gpp-explorer-backend", "version": "0.3.0"}

@app.get("/api/tree/root")
async def tree_root():
    return [
        {"id": "wg:RAN1", "label": "RAN1", "has_children": True},
        {"id": "wg:RAN2", "label": "RAN2", "has_children": True},
        {"id": "wg:RAN3", "label": "RAN3", "has_children": True},
    ]

@app.get("/api/tree/children")
async def tree_children(parent_id: str):
    if not parent_id.startswith("wg:"):
        return []
    working_group = parent_id[3:]
    async with SessionLocal() as session:
        q = select(Meeting).where(Meeting.working_group == working_group).order_by(Meeting.start_date.desc(), Meeting.meeting_number)
        meetings = (await session.execute(q)).scalars().all()
        return [
            {"id": f"meeting:{m.id}", "label": f"{m.meeting_number} — {m.title or 'Meeting'}", "has_children": True}
            for m in meetings
        ]

@app.get("/api/meetings")
async def meetings(working_group: str | None = None):
    async with SessionLocal() as session:
        q = select(Meeting).order_by(Meeting.working_group, Meeting.start_date.desc())
        if working_group:
            q = q.where(Meeting.working_group == working_group)
        return (await session.execute(q)).scalars().all()

@app.get("/api/meetings/{meeting_id:path}")
async def meeting(meeting_id: str):
    async with SessionLocal() as session:
        obj = await session.get(Meeting, meeting_id)
        return obj

@app.get("/api/tdocs")
async def tdocs(meeting_id: str | None = None):
    async with SessionLocal() as session:
        q = select(TDoc).order_by(TDoc.id)
        if meeting_id:
            q = q.where(TDoc.meeting_id == meeting_id)
        return (await session.execute(q)).scalars().all()

@app.get("/api/sync/status")
async def sync_status():
    async with SessionLocal() as session:
        r = (await session.execute(select(SyncRun).order_by(SyncRun.id.desc()).limit(1))).scalars().first()
        if not r:
            return {"status": "never"}
        return {
            "status": r.status,
            "started_at": r.started_at,
            "finished_at": r.finished_at,
            "meetings_seen": r.meetings_seen,
            "errors": r.errors,
            "message": r.message,
        }

@app.post("/api/sync")
async def sync(background_tasks: BackgroundTasks):
    background_tasks.add_task(run_sync)
    return {"status": "started"}
