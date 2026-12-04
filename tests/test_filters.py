import unittest

from src.filters import (
    overdue_tasks, search_descriptions, tasks_for_module,
    tasks_with_status, upcoming_tasks,
)
from tests.examples import TODAY, example_task


class FilterTests(unittest.TestCase):
    def setUp(self):
        self.late = example_task(1, "Hand in lab", days=-2)
        self.today = example_task(2, "Book exam", module="Maths")
        self.week = example_task(3, "Lab notes", days=7)
        self.later = example_task(4, "Read chapter", days=8, module="History")
        self.finished = example_task(5, "First LAB", days=3, status="completed")
        self.tasks = [self.late, self.today, self.week, self.later, self.finished]

    def test_completed_list_contains_only_finished_tasks(self):
        self.assertEqual(tasks_with_status(self.tasks, "completed"), [self.finished])

    def test_search_finds_every_description_regardless_of_case_and_status(self):
        expected = [self.late, self.week, self.finished]
        self.assertEqual(search_descriptions(self.tasks, "lab"), expected)
        self.assertEqual(search_descriptions(self.tasks, "LAB"), expected)

    def test_search_only_uses_descriptions(self):
        self.assertEqual(search_descriptions(self.tasks, "Science"), [])

    def test_module_filter_includes_all_tasks_in_the_module(self):
        matches = tasks_for_module(self.tasks, "science")
        self.assertEqual(matches, [self.late, self.week, self.finished])
        self.assertEqual(tasks_for_module(self.tasks, "Economics"), [])

    def test_overdue_excludes_today_and_completed_tasks(self):
        finished_late = example_task(6, days=-4, status="completed")
        self.tasks.append(finished_late)
        self.assertEqual(overdue_tasks(self.tasks, TODAY), [self.late])

    def test_upcoming_includes_today_and_the_last_day(self):
        matches = upcoming_tasks(self.tasks, TODAY, 7)
        self.assertEqual(matches, [self.today, self.week])

    def test_zero_days_selects_today_only(self):
        self.assertEqual(upcoming_tasks(self.tasks, TODAY, 0), [self.today])

    def test_upcoming_rejects_negative_and_fractional_days(self):
        for days in (-1, 1.5):
            with self.subTest(days=days):
                with self.assertRaises(ValueError):
                    upcoming_tasks(self.tasks, TODAY, days)
