"""Optional background monitoring scheduler thread."""
from __future__ import annotations

import logging
import threading

from app.database.session import SessionLocal
from app.models.settings import SystemSetting
from app.services.monitoring_service import run_batch_live_check

logger = logging.getLogger("cnms.scheduler")


class BackgroundMonitorScheduler:
    """Runs authorized live checks periodically only when explicitly enabled."""

    def __init__(self) -> None:
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True, name="cnms-monitor-loop")
        self._thread.start()
        logger.info("Background monitoring scheduler thread started.")

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)

    def _loop(self) -> None:
        while not self._stop_event.is_set():
            interval = 300
            try:
                with SessionLocal() as db:
                    cfg = db.get(SystemSetting, 1)
                    if cfg:
                        interval = max(10, int(cfg.monitor_interval_seconds))
                        if cfg.background_monitor_enabled:
                            run_batch_live_check(db, check_type="icmp")
            except Exception as exc:  # pragma: no cover - defensive daemon guard
                logger.warning("Background monitor cycle error: %s", type(exc).__name__)
            self._stop_event.wait(interval)


scheduler = BackgroundMonitorScheduler()
