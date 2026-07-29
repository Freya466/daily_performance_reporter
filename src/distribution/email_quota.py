# src/distribution/email_quota.py
import contextlib
import json
import os
import time
from datetime import date


class QuotaExceededError(Exception):
    """Raised when a send would exceed the provider's daily email allowance."""


@contextlib.contextmanager
def _file_lock(lock_path: str, timeout: float = 10.0, stale_after: float = 60.0):
    """Cross-process mutex built on exclusive file creation.

    O_CREAT|O_EXCL is atomic on both Windows and POSIX, which keeps this
    dependency-free (fcntl does not exist on Windows, msvcrt.locking has
    different semantics). A lock older than stale_after is assumed to be
    debris from a killed process and is broken rather than waited on forever.
    """
    deadline = time.monotonic() + timeout
    fd = None
    while fd is None:
        try:
            fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            try:
                if time.time() - os.path.getmtime(lock_path) > stale_after:
                    os.unlink(lock_path)
                    continue
            except FileNotFoundError:
                continue  # holder released it in the meantime; retry immediately
            if time.monotonic() >= deadline:
                raise TimeoutError(
                    f"Timed out after {timeout}s waiting for the email quota lock "
                    f"at {lock_path}. If no other run is active, delete that file."
                )
            time.sleep(0.05)
    try:
        yield
    finally:
        os.close(fd)
        with contextlib.suppress(FileNotFoundError):
            os.unlink(lock_path)


class DailyEmailQuota:
    """Tracks recipients emailed per calendar day against the provider's cap.

    State lives in a small JSON file so the count survives between the daily
    scheduler run and any ad-hoc sends from the dashboard. The counter resets
    automatically the first time it is touched on a new date. Updates are taken
    under a lock file so the scheduler and dashboard cannot lose each other's
    increments when they overlap.
    """

    def __init__(self, max_per_day: int, state_path: str = "data/email_quota.json"):
        self.max_per_day = max_per_day
        self.state_path = state_path
        self.lock_path = state_path + ".lock"

    def _load(self) -> dict:
        today = date.today().isoformat()
        try:
            with open(self.state_path, "r", encoding="utf-8") as f:
                state = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {"date": today, "count": 0}
        # A stale date means a new day has started; the allowance resets.
        if state.get("date") != today:
            return {"date": today, "count": 0}
        return {"date": today, "count": int(state.get("count", 0))}

    def _save(self, state: dict) -> None:
        os.makedirs(os.path.dirname(self.state_path) or ".", exist_ok=True)
        # Write-then-rename so a crash mid-write cannot leave a truncated file.
        tmp_path = f"{self.state_path}.tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(state, f)
        os.replace(tmp_path, self.state_path)

    def used_today(self) -> int:
        return self._load()["count"]

    def remaining(self) -> int:
        return max(0, self.max_per_day - self.used_today())

    def check(self, recipient_count: int) -> None:
        """Raise if sending to this many recipients would breach the cap."""
        remaining = self.remaining()
        if recipient_count > remaining:
            raise QuotaExceededError(
                f"Daily email quota exhausted: {self.used_today()}/{self.max_per_day} "
                f"already sent today, {remaining} remaining, "
                f"but this delivery needs {recipient_count}."
            )

    def consume(self, recipient_count: int) -> int:
        """Record a completed send. Returns the new running total.

        The read-modify-write happens under the lock, so two concurrent runs
        increment rather than overwrite one another.
        """
        os.makedirs(os.path.dirname(self.state_path) or ".", exist_ok=True)
        with _file_lock(self.lock_path):
            state = self._load()
            state["count"] += recipient_count
            self._save(state)
            total = state["count"]
        if total > self.max_per_day:
            # The pre-send check passed but a concurrent run consumed the
            # headroom before this one committed. The mail is already out;
            # record it truthfully and make the overshoot visible.
            print(f"[Email API] WARNING: daily quota overshot - {total}/{self.max_per_day} "
                  f"sent today. A concurrent run consumed the remaining allowance.")
        return total
