from datetime import date

from src.deadline import parse_deadline, parse_semester_deadline
from src.filters import tasks_with_status
from src.overview import task_summary
from src.storage import save_task, write_tasks
from src.task import MODULES, find_task, next_task_id, read_description, read_difficulty, task_record


def read_module_choice(prompt):
    for number, module in MODULES.items():
        print(f"  {number}. {module}")
    choice = input(prompt).strip()
    while choice and choice not in MODULES:
        print("Please choose a number from 1 to 5.")
        choice = input(prompt).strip()
    return choice


def read_module(current=None):
    print("\nChoose your module")
    if current is None:
        prompt = "Module number (Enter for Unassigned): "
    else:
        prompt = f"Module number (Enter to keep {current}): "

    choice = read_module_choice(prompt)
    if choice:
        return MODULES[choice]
    if current is not None:
        return current
    return "Unassigned"


def select_task(tasks):
    selected = None
    if tasks:
        for task in tasks:
            print(f"#{task['id']} {task['description']} [{task['status']}]")
        choice = input("Task ID: ").strip()
        if choice.isdecimal():
            selected = find_task(tasks, int(choice))
    if selected is None:
        raise ValueError("Task not found.")
    return selected


def read_field(label, current=None):
    if current is not None:
        label = f"{label} [{current}]"
    answer = input(f"{label}: ")
    value = answer.strip()
    if answer == "" and current is not None:
        value = current
    return value


def read_deadline(current=None):
    label = "Deadline (YYYY-MM-DD)"
    if current is not None:
        answer = read_field(label, current)
        if answer == current:
            return parse_deadline(answer)
        return parse_semester_deadline(answer)

    deadline = None
    while deadline is None:
        answer = read_field(label)
        try:
            deadline = parse_semester_deadline(answer)
        except ValueError as error:
            print(error)
    return deadline


def read_task(task_id, previous=None):
    if previous is None:
        previous = {}
    else:
        print("Press Enter to keep the current value.")
    answer = read_field("Description", previous.get("description"))
    description = read_description(answer)
    due_date = read_deadline(previous.get("deadline"))
    answer = read_field("Difficulty (1-5)", previous.get("difficulty"))
    difficulty = read_difficulty(answer)
    module = read_module(previous.get("module"))
    status = previous.get("status", "active")
    task = task_record(task_id, description, due_date, difficulty, module, status)
    return task


def add_task(tasks):
    task_id = next_task_id(tasks)
    task = read_task(task_id)
    saved = save_task(tasks, task)
    return f"Task added successfully. ID: {saved['id']}\nYou're ready to get started! ✨"


def show_details(tasks):
    task = select_task(tasks)
    details = task_summary(task, date.today())
    return details


def edit_task(tasks):
    previous = select_task(tasks)
    edited = read_task(previous["id"], previous)
    saved = save_task(tasks, edited, previous)
    return f"Task updated successfully.\n#{saved['id']} {saved['description']}"


def complete_tasks(tasks):
    active = tasks_with_status(tasks, "active")
    if not active:
        return "No active tasks."

    print("Choose one or more active tasks to complete.")
    for task in active:
        print(f"  #{task['id']} {task['description']} | {task['module']} | {task['deadline']}")
    answer = input("Task IDs (e.g. 1, 3; Enter to cancel): ").strip()
    if not answer:
        return "Completion cancelled."

    choices = answer.replace(",", " ").split()
    if not choices or any(not choice.isdecimal() for choice in choices):
        raise ValueError("Enter task IDs using numbers separated by spaces or commas.")

    selected_ids = set()
    for choice in choices:
        task_id = int(choice)
        task = find_task(tasks, task_id)
        if task is None:
            raise ValueError(f"Task not found. ID: {task_id}")
        if task["status"] == "completed":
            raise ValueError(f"Task is already completed. ID: {task_id}")
        selected_ids.add(task_id)

    updated = []
    completed = []
    for task in tasks:
        if task["id"] in selected_ids:
            task = dict(task, status="completed")
            completed.append(f"  ✅ #{task['id']} {task['description']}")
        updated.append(task)

    write_tasks(updated)
    tasks[:] = updated
    if len(completed) == 1:
        title = "Task marked as completed ✅."
    else:
        title = f"{len(completed)} tasks marked as completed ✅."
    return "\n".join([title, *completed, "Good job! 🎉🤌"])
