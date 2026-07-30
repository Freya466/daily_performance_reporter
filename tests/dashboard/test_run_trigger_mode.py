import unittest
from unittest import mock

import app as dashboard_app  # path set up in tests/dashboard/__init__.py


class RunTriggerModeTestCase(unittest.TestCase):
    """The scheduled run and the manual click share run_pipeline_job(). The
    caller must pick the retry budget - a mode hardcoded inside that function
    silently applies to both."""

    def setUp(self):
        self.distributor_cls = mock.patch.object(dashboard_app, "EmailDistributor").start()
        self.scraper_cls = mock.patch.object(dashboard_app, "MetricsSiteScraper").start()
        self.pipeline_cls = mock.patch.object(
            dashboard_app, "ReportPipelineOrchestrator").start()
        mock.patch.object(dashboard_app, "get_distribution_config",
                          return_value={"email": {"recipients": ["a@x.com"],
                                                  "run_time": "08:00"}}).start()
        self.addCleanup(mock.patch.stopall)
        dashboard_app.STATE["running"] = False

    def _interactive_flag(self):
        return self.distributor_cls.call_args.kwargs["interactive"]

    def _scraper_interactive_flag(self):
        return self.scraper_cls.call_args.kwargs["interactive"]


class TestJobHonoursCallerMode(RunTriggerModeTestCase):
    def test_default_is_the_patient_scheduled_budget(self):
        dashboard_app.run_pipeline_job()
        self.assertFalse(self._interactive_flag())

    def test_explicit_scheduled_call_is_not_interactive(self):
        dashboard_app.run_pipeline_job(interactive=False)
        self.assertFalse(self._interactive_flag())

    def test_explicit_manual_call_is_interactive(self):
        dashboard_app.run_pipeline_job(interactive=True)
        self.assertTrue(self._interactive_flag())

    def test_scraper_gets_the_same_budget_as_the_distributor(self):
        # A manual click must fail fast at every stage; the scrape is the
        # longer of the two tails, so it cannot be left on the patient budget.
        dashboard_app.run_pipeline_job(interactive=True)
        self.assertTrue(self._scraper_interactive_flag())
        self.assertEqual(self._scraper_interactive_flag(), self._interactive_flag())

    def test_scheduled_run_keeps_scraper_patient(self):
        dashboard_app.run_pipeline_job(interactive=False)
        self.assertFalse(self._scraper_interactive_flag())

    def test_scraper_is_injected_into_the_pipeline(self):
        dashboard_app.run_pipeline_job(interactive=True)
        self.assertIs(self.pipeline_cls.call_args.kwargs["data_source"],
                      self.scraper_cls.return_value)

    def test_trigger_recorded_in_last_run_state(self):
        dashboard_app.run_pipeline_job(interactive=True)
        self.assertEqual(dashboard_app.STATE["last_run"]["trigger"], "manual")
        dashboard_app.run_pipeline_job(interactive=False)
        self.assertEqual(dashboard_app.STATE["last_run"]["trigger"], "scheduled")


class TestSchedulerWiring(RunTriggerModeTestCase):
    def test_scheduled_job_runs_with_patient_budget(self):
        import schedule
        dashboard_app.setup_schedule()
        self.addCleanup(schedule.clear)
        self.assertTrue(schedule.jobs, "no job was scheduled")
        job_func = schedule.jobs[0].job_func
        assert job_func is not None, "scheduled job has no callable attached"
        job_func()  # invoke exactly as the scheduler would
        self.assertFalse(self._interactive_flag(),
                         "the 08:00 run must not use the manual retry budget")
        self.assertFalse(self._scraper_interactive_flag(),
                         "the 08:00 scrape must not use the manual retry budget")


class TestRunNowWiring(RunTriggerModeTestCase):
    def test_manual_endpoint_runs_with_short_budget(self):
        class ImmediateThread:
            """Stands in for threading.Thread and runs the body inline, so the
            assertion below observes the real call rather than a race."""

            def __init__(self, target, kwargs=None, daemon=None):
                self._target = target
                self._kwargs = kwargs or {}

            def start(self):
                self._target(**self._kwargs)

        with mock.patch.object(dashboard_app.threading, "Thread", ImmediateThread):
            dashboard_app.app.test_client().post("/api/run-now")

        self.assertTrue(self._interactive_flag(),
                        "a dashboard click must use the short retry budget")


if __name__ == "__main__":
    unittest.main()
