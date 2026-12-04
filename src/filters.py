from src.deadline import days_until
from src.task import normalize_module


def tasks_with_status(tasks, status):
    matches = []
    for task in tasks:
        if task["status"] == status:
            matches.append(task)
    return matches


def search_descriptions(tasks, word):
    word = word.strip().casefold()
    matches = []
    for task in tasks:
        if word in task["description"].casefold():
            matches.append(task)
    return matches


def tasks_for_module(tasks, module):
    module = normalize_module(module).casefold()
    matches = []
    for task in tasks:
        if task["module"].casefold() == module:
            matches.append(task)
    return matches


def overdue_tasks(tasks, today):
    overdue = []
    for task in tasks_with_status(tasks, "active"):
        if days_until(task, today) < 0:
            overdue.append(task)
    return overdue


def upcoming_tasks(tasks, today, days):
    if type(days) is not int or days < 0:
        raise ValueError("Enter a whole number of days, zero or greater.")
    upcoming = []
    for task in tasks_with_status(tasks, "active"):
        days_left = days_until(task, today)
        if 0 <= days_left <= days:
            upcoming.append(task)
    return upcoming
