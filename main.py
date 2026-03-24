import logging
import sys

import pandas as pd

TODO = "todo.csv"
COM = "complete.csv"

logger = logging.getLogger(__name__)


def _configure_logging() -> None:
    """Single place for log format — avoids duplicate handlers if main is re-imported."""
    if not logging.root.handlers:
        logging.basicConfig(
            level=logging.INFO,
            format="%(levelname)s %(name)s: %(message)s",
            stream=sys.stderr,
        )


def _read_csv_or_init(path: str, columns: list[str]) -> pd.DataFrame:
    try:
        df = pd.read_csv(path)
        logger.info("Loaded %s (%s rows).", path, len(df))
        return df
    except FileNotFoundError:
        logger.info("Storage file missing; starting empty: %s", path)
        print(f"{path} not found. Starting with an empty list.")
        return pd.DataFrame(columns=columns)
    except (pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
        # Recovering by wiping local state is destructive — must be visible in logs.
        logger.warning(
            "CSV unreadable for %s (%s); resetting to empty DataFrame. "
            "Inspect or back up the file before continuing.",
            path,
            type(exc).__name__,
            exc_info=True,
        )
        print(f"Could not read {path} (invalid or empty). Started fresh; see log for detail.")
        return pd.DataFrame(columns=columns)
    except OSError as exc:
        logger.error("Cannot read %s: %s", path, exc, exc_info=True)
        raise SystemExit(f"Cannot read {path}. Check permissions and disk.") from exc


def load_data():
    todo_df = _read_csv_or_init(TODO, ["Task", "Status"])
    com_df = _read_csv_or_init(COM, ["Task"])
    return todo_df, com_df


def save_data(todo_df, com_df):
    try:
        todo_df.to_csv(TODO, index=False)
        com_df.to_csv(COM, index=False)
    except OSError as exc:
        logger.error("Failed to save lists: %s", exc, exc_info=True)
        raise SystemExit("Could not write CSV files. Your changes were not saved.") from exc
    logger.debug("Wrote %s and %s.", TODO, COM)


def add_task(todo_df, com_df, task):
    if todo_df is None:
        todo_df = pd.DataFrame(columns=["Task", "Status"])
    new_task = pd.DataFrame({"Task": [task], "Status": ["Pending"]})
    todo_df = pd.concat([todo_df, new_task], ignore_index=True)
    save_data(todo_df, com_df)
    logger.info("Added task %r (todo count=%s).", task, len(todo_df))
    return todo_df


# The .loc function allows you to access and modify DataFrame rows by label (index).
def mark_task_done(todo_df, com_df, task):
    if task in todo_df["Task"].values:
        todo_df.loc[todo_df["Task"] == task, "Status"] = "Done"
        com_df.loc[len(com_df)] = [task]
        logger.info("Marked done: %r", task)
    else:
        logger.warning("mark_task_done: no match for task name %r", task)
        print("Task not found.")
    save_data(todo_df, com_df)


def display_todo_list(todo_df):
    print("\nTO-DO List")
    print(todo_df)


def display_completed_list(com_df):
    print("\nCompleted Task List")
    print(com_df)


def main():
    _configure_logging()
    logger.info("Todo CLI starting.")
    todo_df, com_df = load_data()

    while True:
        print("\nMenu:")
        print("1. Add Task")
        print("2. Mark Task as Done")
        print("3. Display Todo List")
        print("4. Display Completed List")
        print("5. Quit")

        choice = input("Enter your choice: ")

        if choice == "1":
            task = input("Enter task: ")
            todo_df = add_task(todo_df, com_df, task)
        elif choice == "2":
            task = input("Enter task to mark as done: ")
            mark_task_done(todo_df, com_df, task)
        elif choice == "3":
            display_todo_list(todo_df)
        elif choice == "4":
            display_completed_list(com_df)
        elif choice == "5":
            logger.info("Exit requested.")
            break
        else:
            logger.debug("Invalid menu choice: %r", choice)
            print("Invalid choice. Please try again.")


if __name__ == "__main__":
    main()
