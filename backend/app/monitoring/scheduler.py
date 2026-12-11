import logging
from typing import Callable, Optional

logger = logging.getLogger(__name__)


class MonitoringScheduler:
    def __init__(self, interval_seconds: int = 3600):
        self.interval_seconds = interval_seconds
        self._scheduler = None

    def start(self, job_func: Callable[[], None]) -> None:
        from apscheduler.schedulers.background import BackgroundScheduler

        if self._scheduler is not None:
            return
        self._scheduler = BackgroundScheduler(timezone="UTC")
        self._scheduler.add_job(
            job_func,
            "interval",
            seconds=self.interval_seconds,
            id="policy_source_monitor",
            replace_existing=True,
            max_instances=1,
        )
        self._scheduler.start()
        logger.info("MonitoringScheduler started with interval=%ss", self.interval_seconds)

    def shutdown(self) -> None:
        if self._scheduler is not None:
            self._scheduler.shutdown(wait=False)
            self._scheduler = None
