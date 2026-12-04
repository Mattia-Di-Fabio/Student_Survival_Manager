import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

from src.cli.task_lists import (
    filter_by_module, search_tasks, show_completed, show_overdue, show_prioritized,
    show_upcoming,
)
from tests.examples import TODAY, example_task


class TaskListTests(unittest.TestCase):
    def test_completed_list_shows_description_module_and_deadline(self):
        active = example_task(1, "Prepare slides")
        finished = example_task(2, "Hand in essay", module="History", status="completed")
        text = show_completed([active, finished])
        self.assertIn("Hand in essay [completed]", text)
        self.assertIn("Module: History", text)
        self.assertIn("Deadline: 2026-04-10", text)
        self.assertNotIn("Prepare slides", text)

    def test_empty_lists_display_the_acceptance_messages(self):
        cases = [
            (show_completed, "No completed tasks."),
            (show_prioritized, "No active tasks."),
            (show_overdue, "No overdue tasks."),
            (filter_by_module, "No matching tasks."),
            (show_upcoming, "No matching tasks."),
            (search_tasks, "No matching tasks."),
        ]
        for action, message in cases:
            with self.subTest(action=action):
                with patch("builtins.input", return_value="7"):
                    result = action([])
                self.assertEqual(result, message)

    def test_search_prints_the_status_of_every_match(self):
        tasks = [example_task(), example_task(2, "Second lab", status="completed")]
        with patch("builtins.input", return_value="LAB"):
            result = search_tasks(tasks)
        self.assertIn("Lab report [active]", result)
        self.assertIn("Second lab [completed]", result)

    def test_module_without_matches(self):
        tasks = [example_task(module="Math"), example_task(2, module="PoM", status="completed")]
        output = StringIO()
        with redirect_stdout(output), patch("builtins.input", return_value="3"):
            result = filter_by_module(tasks)
        self.assertEqual(result, "No matching tasks.")
        self.assertIn("3. Digital Business", output.getvalue())

    def test_module_shows_active_and_completed_matches(self):
        first = example_task(1, "First essay", module="Digital Business")
        second = example_task(2, "Second essay", module="Digital Business")
        finished = example_task(3, "Finished essay", module="Digital Business", status="completed")
        other = example_task(4, "Math revision", module="Math")
        with redirect_stdout(StringIO()), patch("builtins.input", return_value="3"):
            result = filter_by_module([first, second, finished, other])
        self.assertIn("First essay [active]", result)
        self.assertIn("Second essay", result)
        self.assertIn("Finished essay [completed]", result)
        self.assertNotIn("Math revision", result)

    def test_prioritized_list_breaks_ties_with_the_earlier_deadline(self):
        due_today = example_task(1, "Due today", difficulty=5)
        overdue = example_task(2, "Late lab", days=-1, difficulty=5)
        low_priority = example_task(3, "Easy lab", difficulty=1)
        finished = example_task(4, "Done already", difficulty=5, status="completed")
        with patch("src.cli.task_lists.date") as clock:
            clock.today.return_value = TODAY
            result = show_prioritized([due_today, overdue, low_priority, finished])
        self.assertLess(result.index("Late lab"), result.index("Due today"))
        self.assertLess(result.index("Due today"), result.index("Easy lab"))
        self.assertNotIn("Done already", result)

    def test_overdue_and_upcoming_show_different_tasks(self):
        tasks = [
            example_task(1, "Late lab", days=-1),
            example_task(2, "Due today"),
            example_task(3, "Day seven", days=7),
            example_task(4, "Day eight", days=8),
            example_task(5, "Finished late", days=-1, status="completed"),
            example_task(6, "Finished early", days=2, status="completed"),
        ]
        with patch("src.cli.task_lists.date") as clock:
            clock.today.return_value = TODAY
            overdue = show_overdue(tasks)
            with patch("builtins.input", return_value="7"):
                upcoming = show_upcoming(tasks)
        self.assertIn("Late lab", overdue)
        self.assertIn("OVERDUE", overdue)
        self.assertNotIn("Due today", overdue)
        self.assertNotIn("Finished late", overdue)
        self.assertIn("Due today", upcoming)
        self.assertIn("Day seven", upcoming)
        for excluded in ("Late lab", "Day eight", "Finished late", "Finished early"):
            self.assertNotIn(excluded, upcoming)

    def test_invalid_day_input_gives_a_readable_error(self):
        for value in ("-1", "2.5", "seven", ""):
            with self.subTest(value=value):
                with patch("builtins.input", return_value=value):
                    result = show_upcoming([])
                self.assertEqual(result, "Enter a whole number of days, zero or greater.")
