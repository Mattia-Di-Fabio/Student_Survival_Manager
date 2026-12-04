import json
import unittest
from contextlib import redirect_stdout
from datetime import date
from io import StringIO
from tempfile import TemporaryDirectory
from unittest.mock import patch

from src.cli.menu import run, show_menu
from src.storage import load_tasks, write_tasks
from tests.examples import example_task


class MenuTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        location = patch("src.storage.PROJECT_FOLDER", self.folder)
        location.start()
        self.addCleanup(location.stop)

    def run_menu(self, answers):
        output = StringIO()
        with redirect_stdout(output), patch("builtins.input", side_effect=answers):
            run()
        return output.getvalue()

    def test_student_session_and_restart(self):
        answers = [
            "3", "Draft essay", "2026-09-01", "5", "",
            "9", "1", "History essay", "", "", "5",
            "4", "ESSAY", "5", "6", "1", "7", "5", "8", "10", "7",
            "12", "11", "1", "1", "2", "0",
        ]
        with patch("src.cli.menu.date") as menu_date, patch("src.cli.task_lists.date") as list_date:
            menu_date.today.return_value = date(2026, 9, 2)
            list_date.today.return_value = date(2026, 9, 2)
            output = self.run_menu(answers)
        for message in ("Task added successfully. ID: 1", "Task updated successfully.",
                        "History essay [active]", "OVERDUE", "No matching tasks.",
                        "Report saved successfully.", "Task marked as completed ✅.",
                        "✅ Completed tasks", "History essay [completed]", "Goodbye!"):
            self.assertIn(message, output)
        with open(f"{self.folder}/survival_report.txt", encoding="utf-8") as file:
            report = file.read()
        self.assertIn("History essay [active]", report)
        self.assertIn("Overall Panic Score: 5.00", report)

        output = self.run_menu(["5", "11", "0"])
        self.assertIn("✅ Completed tasks        | 1", output)
        self.assertIn("📊 Overall Panic Score    | 0.00", output)
        self.assertIn("No active tasks.", output)
        self.assertEqual(output.count("No active tasks."), 2)

    def test_rejected_input_returns_to_the_menu_and_preserves_tasks(self):
        answers = [
            "bad option", "3", "Read", "2026-10-21", "2", "1",
            "3", "",
            "9", "1", "Changed", "2026-02-30",
            "10", "-1", "6", "99", "0",
        ]
        output = self.run_menu(answers)
        for message in ("Choose a number", "Enter a description", "Enter a valid deadline",
                        "whole number of days", "Task not found.", "Goodbye!"):
            self.assertIn(message, output)
        tasks = load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["description"], "Read")
        self.assertEqual(tasks[0]["module"], "Math")

    def test_damaged_data_is_reported_on_startup(self):
        path = f"{self.folder}/tasks.json"
        with open(path, "w", encoding="utf-8") as file:
            file.write("broken")
        output = self.run_menu(["0"])
        self.assertIn("Could not load tasks:", output)
        with open(path, encoding="utf-8") as file:
            self.assertEqual(file.read(), "broken")

    def test_invalid_difficulty_stops_before_the_module_and_creates_nothing(self):
        output = self.run_menu(["3", "Read", "2026-10-21", "6", "0"])
        self.assertIn("Difficulty must be a whole number from 1 to 5.", output)
        self.assertNotIn("Task added successfully.", output)
        self.assertEqual(load_tasks(), [])

    def test_module_choice_retries_and_is_saved(self):
        answers = ["3", "Read", "2026-10-21", "2", "7", "3", "0"]
        output = self.run_menu(answers)
        self.assertIn("Please choose a number from 1 to 5.", output)
        self.assertIn("Task added successfully. ID: 1", output)
        self.assertEqual(load_tasks()[0]["module"], "Digital Business")

    def test_filter_uses_the_add_menu_order_for_all_five_modules(self):
        modules = ["Math", "PoM", "Digital Business", "Statistics", "Programming"]
        old_names = ["math", "pom", "digital business", "STATISTICS", "programming"]
        tasks = []
        for number, old_name in enumerate(old_names, 1):
            task = example_task(number, f"Assignment {number}")
            task["module"] = old_name
            tasks.append(task)
        with open(f"{self.folder}/tasks.json", "w", encoding="utf-8") as file:
            json.dump(tasks, file)

        for number, module in enumerate(modules, 1):
            with self.subTest(module=module):
                output = self.run_menu(["7", str(number), "0"])
                self.assertIn(f"  {number}. {module}", output)
                self.assertIn(f"Assignment {number} [active]", output)
                self.assertIn(f"Module: {module} |", output)
                self.assertEqual(output.count("[active]"), 1)

        output = self.run_menu(["7", "digital business", "6", "", "0"])
        self.assertEqual(output.count("Please choose a number from 1 to 5."), 2)
        self.assertNotIn("Assignment 3 [active]", output)
        self.assertIn("Filter cancelled.", output)

    def test_adding_task_retries_only_the_deadline_until_it_is_valid(self):
        answers = [
            "3", "Read", "2026-09-31", "30/09/2026", "2025-11-25", "2027-01-16",
            "2027-01-15", "2", "2", "0",
        ]
        output = StringIO()
        with redirect_stdout(output), patch("builtins.input", side_effect=answers) as inputs:
            run()
        prompts = [call.args[0] for call in inputs.call_args_list]
        self.assertEqual(prompts.count("Description: "), 1)
        self.assertEqual(prompts.count("Deadline (YYYY-MM-DD): "), 5)
        self.assertEqual(output.getvalue().count("Enter a valid deadline"), 2)
        self.assertEqual(output.getvalue().count("2026-09-01 to 2027-01-15"), 2)
        self.assertIn("Task added successfully. ID: 1", output.getvalue())

        tasks = load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["description"], "Read")
        self.assertEqual(tasks[0]["deadline"], "2027-01-15")

    def test_cannot_edit_or_complete_a_missing_task(self):
        output = self.run_menu(["9", "11", "0"])
        self.assertIn("Task not found.", output)
        self.assertIn("No active tasks.", output)
        self.assertNotIn("Task updated successfully.", output)
        self.assertNotIn("Task marked as completed", output)
        self.assertEqual(load_tasks(), [])

    def test_write_failure_returns_to_the_dashboard_without_confirming(self):
        answers = ["3", "Read", "2026-10-21", "2", "1", "1", "0"]
        with patch("src.storage.os.replace", side_effect=PermissionError("Access denied")):
            output = self.run_menu(answers)
        self.assertIn("Could not write the file: Access denied", output)
        self.assertNotIn("Task added successfully.", output)
        self.assertEqual(output.count("📚 Active tasks           | 0"), 2)
        self.assertEqual(load_tasks(), [])

    def test_interrupted_form_exits_without_saving(self):
        for interruption in (EOFError(), KeyboardInterrupt()):
            with self.subTest(interruption=interruption):
                output = self.run_menu(["3", "Draft", interruption])
                self.assertIn("Goodbye!", output)
                self.assertNotIn("Task added successfully.", output)
                self.assertEqual(load_tasks(), [])

    def test_failed_export_does_not_announce_a_saved_report(self):
        with patch("src.cli.menu.save_report", side_effect=PermissionError("Access denied")):
            output = self.run_menu(["12", "1", "0"])
        self.assertIn("Could not write the file: Access denied", output)
        self.assertNotIn("Report saved successfully.", output)
        self.assertEqual(output.count("📚 Active tasks           | 0"), 2)

    def test_dashboard_is_a_table_with_emojis_and_values(self):
        output = self.run_menu(["1", "0"])
        lines = output.splitlines()
        title = "|       Your study status at a glance        |"
        border = "+============================================+"
        separator = "+---------------------------+----------------+"
        self.assertEqual(lines.count(title), 2)
        for index, line in enumerate(lines):
            if line == title:
                self.assertEqual(lines[index - 1], border)
                self.assertEqual(lines[index + 1], border)
                self.assertEqual(lines[index + 3:index + 10:2], [separator] * 4)
                self.assertEqual(lines[index + 11], border)
        self.assertIn("📚 Active tasks           | 0", output)
        self.assertIn("✅ Completed tasks        | 0", output)
        self.assertIn("🧮 Base Panic Points      | 0.00", output)
        self.assertIn("📊 Overall Panic Score    | 0.00", output)
        self.assertIn("🚦 Panic Level            | NO PANIC 😎", output)
        self.assertIn("🌿 You're all caught up.", output)

    def test_menu_is_only_reprinted_on_request(self):
        output = self.run_menu(["1", "5", "", "0"])
        self.assertEqual(output.count("\nMenu\n"), 2)
        opening, results, reopened = output.split("\nMenu\n")
        self.assertIn("--- Your dashboard ---", opening)
        self.assertIn("--- View dashboard ---", results)
        self.assertIn("No active tasks.", results)
        self.assertNotIn("--- View dashboard ---", reopened)

    def test_menu_fits_one_two_or_three_columns(self):
        for width, columns in ((35, 1), (65, 2), (100, 3)):
            with self.subTest(width=width):
                output = StringIO()
                with redirect_stdout(output):
                    show_menu(width)
                rows = output.getvalue().strip().splitlines()[1:]
                self.assertEqual(rows[0].count(". "), columns)
                self.assertTrue(all(len(row) <= width for row in rows))
                self.assertEqual(sum(row.count(". ") for row in rows), 13)

    def test_batch_completion_accepts_commas_spaces_and_duplicate_ids(self):
        tasks = [example_task(1, "Read"), example_task(2, "Write"), example_task(3, "Review")]
        write_tasks(tasks)
        output = self.run_menu(["11", "1, 2 1", "0"])
        self.assertIn("2 tasks marked as completed ✅.", output)
        self.assertIn("✅ #1 Read", output)
        self.assertIn("✅ #2 Write", output)
        self.assertEqual(output.splitlines().count("Good job! 🎉🤌"), 1)
        self.assertEqual([task["status"] for task in load_tasks()], ["completed", "completed", "active"])

    def test_batch_completion_rejects_the_whole_selection_or_can_be_cancelled(self):
        tasks = [example_task(1), example_task(2, status="completed")]
        write_tasks(tasks)
        answers = ["11", "1, xx", "11", "1, 99", "11", "1, 2", "11", "", "0"]
        output = self.run_menu(answers)
        self.assertIn("Enter task IDs using numbers", output)
        self.assertIn("Task not found. ID: 99", output)
        self.assertIn("Task is already completed. ID: 2", output)
        self.assertIn("Completion cancelled.", output)
        self.assertEqual(load_tasks(), tasks)

    def test_failed_batch_save_preserves_tasks_and_dashboard(self):
        tasks = [example_task(1), example_task(2)]
        write_tasks(tasks)
        with patch("src.storage.os.replace", side_effect=PermissionError("Access denied")):
            output = self.run_menu(["11", "1 2", "1", "0"])
        self.assertIn("Could not write the file: Access denied", output)
        self.assertNotIn("marked as completed", output)
        self.assertNotIn("Good job! 🎉", output)
        self.assertEqual(output.count("📚 Active tasks           | 2"), 2)
        self.assertEqual(load_tasks(), tasks)

    def test_completing_one_of_two_tasks_updates_dashboard_and_priority(self):
        self.run_menu(["3", "First exam", "2026-11-25", "5", "1", "0"])
        answers = [
            "3", "Second exam", "2026-11-25", "5", "", "1",
            "11", "1", "1", "5", "0",
        ]
        with patch("src.cli.menu.date") as clock:
            clock.today.return_value = date(2026, 11, 25)
            output = self.run_menu(answers)

        before, after = output.split("Task marked as completed ✅.", 1)
        self.assertIn("Good job! 🎉🤌", after.splitlines())
        self.assertIn("Task added successfully. ID: 2", before)
        self.assertIn("📚 Active tasks           | 2", before)
        self.assertIn("📊 Overall Panic Score    | 15.00", before)
        self.assertIn("HIGH 😰", before)
        self.assertIn("🎯 Next up   #1 First exam", before)
        self.assertIn("📚 Active tasks           | 1", after)
        self.assertIn("✅ Completed tasks        | 1", after)
        self.assertIn("📊 Overall Panic Score    | 5.00", after)
        self.assertIn("🎯 Next up   #2 Second exam", after)
        priority = after.split("--- View prioritized tasks ---", 1)[1]
        self.assertIn("Second exam [active]", priority)
        self.assertNotIn("First exam", priority)
        first, second = load_tasks()
        self.assertEqual(first["status"], "completed")
        self.assertEqual(second["module"], "Unassigned")
