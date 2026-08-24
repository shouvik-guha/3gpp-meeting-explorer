from datetime import datetime, timezone
from sqlalchemy import String, Text, DateTime, Integer, Boolean
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
import os

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@db:5432/threegpp")
engine = create_async_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

def utcnow():
    return datetime.now(timezone.utc)

class Meeting(Base):
    __tablename__ = "meetings"
    id: Mapped[str] = mapped_column(String(180), primary_key=True)
    working_group: Mapped[str] = mapped_column(String(20), index=True)
    meeting_number: Mapped[str] = mapped_column(String(100), index=True)
    title: Mapped[str | None] = mapped_column(Text)
    town: Mapped[str | None] = mapped_column(String(255))
    start_date: Mapped[str | None] = mapped_column(String(40))
    end_date: Mapped[str | None] = mapped_column(String(40))
    first_tdoc: Mapped[str | None] = mapped_column(String(120))
    last_tdoc: Mapped[str | None] = mapped_column(String(120))
    ftp_url: Mapped[str | None] = mapped_column(Text)
    portal_url: Mapped[str | None] = mapped_column(Text)
    details_url: Mapped[str | None] = mapped_column(Text)
    agenda_url: Mapped[str | None] = mapped_column(Text)
    report_url: Mapped[str | None] = mapped_column(Text)
    invitation_url: Mapped[str | None] = mapped_column(Text)
    participants_url: Mapped[str | None] = mapped_column(Text)
    files_url: Mapped[str | None] = mapped_column(Text)
    ical_url: Mapped[str | None] = mapped_column(Text)
    source_url: Mapped[str] = mapped_column(Text)
    last_checked: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

class TDoc(Base):
    __tablename__ = "tdocs"
    id: Mapped[str] = mapped_column(String(120), primary_key=True)
    meeting_id: Mapped[str | None] = mapped_column(String(180), index=True)
    working_group: Mapped[str] = mapped_column(String(20), index=True)
    title: Mapped[str | None] = mapped_column(Text)
    source_company: Mapped[str | None] = mapped_column(String(255))
    agenda: Mapped[str | None] = mapped_column(String(100))
    doc_type: Mapped[str | None] = mapped_column(String(100))
    release: Mapped[str | None] = mapped_column(String(100))
    portal_url: Mapped[str | None] = mapped_column(Text)
    ftp_url: Mapped[str | None] = mapped_column(Text)
    filename: Mapped[str | None] = mapped_column(String(255))
    local_path: Mapped[str | None] = mapped_column(Text)
    sha256: Mapped[str | None] = mapped_column(String(64))
    downloaded: Mapped[bool] = mapped_column(Boolean, default=False)
    indexed: Mapped[bool] = mapped_column(Boolean, default=False)
    last_checked: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

class SyncRun(Base):
    __tablename__ = "sync_runs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(30), default="running")
    meetings_seen: Mapped[int] = mapped_column(Integer, default=0)
    errors: Mapped[int] = mapped_column(Integer, default=0)
    message: Mapped[str | None] = mapped_column(Text)

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
