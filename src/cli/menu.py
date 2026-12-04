from datetime import date
from shutil import get_terminal_size

from src.cli import task_forms, task_lists
from src.overview import dashboard_lines, save_report
from src.panic_points import prioritized_tasks
from src.storage import load_tasks


def show_dashboard(tasks):
    today = date.today()
    lines = dashboard_lines(tasks, today)
    icons = ["📚", "✅", "🧮", "📊", "🚦"]
    border = "+" + "=" * 44 + "+"
    separator = "+---------------------------+----------------+"
    title = "Your study status at a glance"
    table = [border, f"|{title:^44}|", border]
    for icon, line in zip(icons, lines):
        label, value = line.split(": ", 1)
        if label == "Panic Level":
            value_width = 13
        else:
            value_width = 14
        table.append(f"| {icon} {label:<22} | {value:<{value_width}} |")
        table.append(separator)
    table[-1] = border
    priorities = prioritized_tasks(tasks, today)
    if priorities:
        next_task = priorities[0]
        table.append(f"🎯 Next up   #{next_task['id']} {next_task['description']}")
    else:
        table.append("🌿 You're all caught up.")
    return "\n".join(table)


def export_report(tasks):
    path = save_report(tasks, date.today())
    return f"Report saved successfully.\nFile: {path}"


MENU = {
    "1": ("View dashboard", show_dashboard),
    "2": ("View completed tasks", task_lists.show_completed),
    "3": ("Add a task", task_forms.add_task),
    "4": ("Search by description", task_lists.search_tasks),
    "5": ("View prioritized tasks", task_lists.show_prioritized),
    "6": ("View task details", task_forms.show_details),
    "7": ("Filter by module", task_lists.filter_by_module),
    "8": ("View overdue tasks", task_lists.show_overdue),
    "9": ("Edit a task", task_forms.edit_task),
    "10": ("Upcoming deadlines", task_lists.show_upcoming),
    "11": ("Complete tasks", task_forms.complete_tasks),
    "12": ("Export a text report", export_report),
}


def show_menu(width):
    items = [" 0. Exit"]
    for number, (label, _) in MENU.items():
        items.append(f"{number:>2}. {label}")

    column_width = max(len(item) for item in items) + 3
    columns = max(1, min(3, width // column_width))
    print("\nMenu")
    for start in range(0, len(items), columns):
        row = items[start:start + columns]
        print("".join(item.ljust(column_width) for item in row).rstrip())


def run_choice(choice, tasks):
    if choice in MENU:
        label, action = MENU[choice]
        print(f"\n--- {label} ---")
        try:
            message = action(tasks)
        except ValueError as error:
            message = str(error)
        except OSError as error:
            message = f"Could not write the file: {error}"
    else:
        message = "Choose a number from 0 to 12."
    return message


def menu_loop(tasks):
    print("\n🎓 Welcome to Student Survival Manager!")
    print("\n--- Your dashboard ---")
    print(show_dashboard(tasks))

    show_menu(get_terminal_size().columns)
    prompt = "\nYour choice (0–12, Enter for menu): "
    choice = input(prompt).strip()
    while choice != "0":
        if choice:
            print(run_choice(choice, tasks))
        else:
            show_menu(get_terminal_size().columns)
        choice = input(prompt).strip()
    print("\nGoodbye! You've got this! 👋")


def run():
    try:
        tasks = load_tasks()
        menu_loop(tasks)
    except (OSError, ValueError) as error:
        print(f"Could not load tasks: {error}")
    except (EOFError, KeyboardInterrupt):
        print("\nGoodbye!")
