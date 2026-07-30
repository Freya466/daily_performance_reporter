# src/orchestrator/scheduler.py
import time

import schedule

from src.config import normalize_run_time
from src.distribution.email_distributor import EmailDistributor
from src.orchestrator.pipeline import ReportPipelineOrchestrator


class ReportScheduler:
    def __init__(self, recipient_list: list):
        self.recipients = recipient_list
        # Set up the infrastructure drivers
        email_driver = EmailDistributor()
        self.pipeline = ReportPipelineOrchestrator(distributor=email_driver)

    def trigger_job(self):
        """The actual task wrapper that the scheduler executes."""
        print("\n[Scheduler] Clock ticked. Initiating automated trigger...")
        try:
            self.pipeline.run_pipeline(recipient_list=self.recipients)
        except Exception as e:
            print(f"[Scheduler Error] Scheduled job failed: {e}")

    def start(self, run_time: str | None):
        """Starts the infinite background scheduling loop.

        A run_time of None means "run once now and exit" - the annotation has to
        allow it, because main.py passes None for manual execution."""
        if run_time is None:
            print("[Scheduler] Internal engine initialized. Running manual execution once...")

            self.trigger_job()
            return

        # `schedule` rejects a non-zero-padded '9:00', so normalize first.
        run_time = normalize_run_time(run_time)
        print(f"[Scheduler] Internal engine initialized. Monitoring for daily run at {run_time}...")

        # # Schedule the job to run every single day at the specified time
        schedule.every().day.at(run_time).do(self.trigger_job)

        # # Infinite loop to keep the background process alive
        try:
            while True:
                schedule.run_pending()
                time.sleep(1) # Sleep 1 second between checks to prevent high CPU usage
        except KeyboardInterrupt:
            print("\n[Scheduler] Engine stopped manually by user.")

        

