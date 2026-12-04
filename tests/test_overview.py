import unittest
from tempfile import TemporaryDirectory

from src.overview import dashboard_lines, save_report, task_summary
from tests.examples import TODAY, example_task


class OverviewTests(unittest.TestCase):
    def test_dashboard_counts_three_active_and_two_completed(self):
        tasks = [example_task(1), example_task(2), example_task(3),
                 example_task(4, status="completed"), example_task(5, status="completed")]
        lines = dashboard_lines(tasks, TODAY)
        self.assertIn("Active tasks: 3", lines)
        self.assertIn("Completed tasks: 2", lines)

    def test_dashboard_with_no_active_tasks(self):
        lines = dashboard_lines([example_task(status="completed")], TODAY)
        self.assertEqual(lines, [
            "Active tasks: 0", "Completed tasks: 1", "Base Panic Points: 0.00",
            "Overall Panic Score: 0.00", "Panic Level: NO PANIC 😎",
        ])

    def test_dashboard_at_fifteen_points(self):
        tasks = [example_task(1, difficulty=5), example_task(2, difficulty=5)]
        lines = dashboard_lines(tasks, TODAY)
        self.assertIn("Base Panic Points: 10.00", lines)
        self.assertIn("Overall Panic Score: 15.00", lines)
        self.assertIn("Panic Level: HIGH 😰", lines)

    def test_task_details_show_all_fields_and_overdue_status(self):
        task = example_task(2, description="Hand in lab", days=-1, difficulty=4)
        text = task_summary(task, TODAY)
        for field in ("#2", "Hand in lab", "active", "Science", "2026-04-09",
                      "OVERDUE", "Difficulty: 4/5", "Panic Points: 4.00"):
            self.assertIn(field, text)

    def test_report_has_the_date_dashboard_and_active_tasks_in_order(self):
        today = example_task(1, "Due today", difficulty=5)
        late = example_task(2, "Late essay", days=-1, difficulty=5)
        finished = example_task(3, "Finished lab", status="completed")
        tasks = [today, finished, late]
        with TemporaryDirectory() as folder:
            path = f"{folder}/report.txt"
            save_report(tasks, TODAY, path)
            with open(path, encoding="utf-8") as file:
                report = file.read()
        self.assertIn("Report date: 2026-04-10", report)
        for field in ("Active tasks: 2", "Completed tasks: 1", "Base Panic Points: 10.00",
                      "Overall Panic Score: 15.00", "Panic Level: HIGH 😰", "Module: Science",
                      "2026-04-09 (OVERDUE)", "2026-04-10 (due today)",
                      "Difficulty: 5/5", "Panic Points: 5.00"):
            self.assertIn(field, report)
        self.assertLess(report.index("Late essay"), report.index("Due today"))
        self.assertNotIn("Finished lab", report)

    def test_empty_report_replaces_the_previous_export(self):
        with TemporaryDirectory() as folder:
            path = f"{folder}/report.txt"
            save_report([example_task()], TODAY, path)
            save_report([], TODAY, path)
            with open(path, encoding="utf-8") as file:
                text = file.read()
        for line in ("Active tasks: 0", "Overall Panic Score: 0.00", "NO PANIC", "No active tasks."):
            self.assertIn(line, text)
        self.assertNotIn("Lab report", text)
