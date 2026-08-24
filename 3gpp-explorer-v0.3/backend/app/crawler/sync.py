from sqlalchemy import select
from ..db import SessionLocal, Meeting, SyncRun, utcnow
from .dynareport import SOURCES, fetch, parse

async def run_sync():
    async with SessionLocal() as session:
        run = SyncRun(status="running")
        session.add(run)
        await session.commit()
        total = errors = 0
        messages = []
        try:
            for source in SOURCES:
                try:
                    rows = parse(source, await fetch(source))
                    total += len(rows)
                    for data in rows:
                        existing = await session.get(Meeting, data["id"])
                        if existing is None:
                            session.add(Meeting(**data))
                        else:
                            for key, value in data.items():
                                if key != "id":
                                    setattr(existing, key, value)
                            existing.last_checked = utcnow()
                except Exception as exc:
                    errors += 1
                    messages.append(f"{source.group}: {exc}")
            run.meetings_seen = total
            run.errors = errors
            run.status = "success" if errors == 0 else "partial"
            run.finished_at = utcnow()
            run.message = "; ".join(messages)[:4000] or None
            await session.commit()
            return {"status": run.status, "meetings_seen": total, "errors": errors, "message": run.message}
        except Exception as exc:
            await session.rollback()
            run.status = "failed"
            run.message = str(exc)
            run.finished_at = utcnow()
            session.add(run)
            await session.commit()
            raise
