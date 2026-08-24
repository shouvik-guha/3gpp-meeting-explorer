from apscheduler.schedulers.asyncio import AsyncIOScheduler
from zoneinfo import ZoneInfo

_scheduler = AsyncIOScheduler(timezone=ZoneInfo("Asia/Kolkata"))

def start_scheduler(job):
    for hour in (0, 6, 12, 18):
        _scheduler.add_job(job, "cron", hour=hour, minute=0, id=f"sync-{hour}", replace_existing=True)
    if not _scheduler.running:
        _scheduler.start()

def stop_scheduler():
    if _scheduler.running:
        _scheduler.shutdown(wait=False)
