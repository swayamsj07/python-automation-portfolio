
import tkinter as tk
import uuid
from pathlib import Path
from tkinter import filedialog

APP_NAME = "Python Batch Renamer"
VERSION = "1.0.1"

INVALID_CHARACTERS = '<>:"/\\|?*'
RESERVED_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}


def select_folder():
    """Ask the user to select a folder."""
    root = tk.Tk()
    root.withdraw()

    try:
        folder = filedialog.askdirectory(
            title="Select the folder containing files to rename"
        )
    finally:
        root.destroy()

    return Path(folder) if folder else None


def get_files(folder):
    """Return regular, non-symlink files in the selected folder."""
    return sorted(
        (
            item for item in folder.iterdir()
            if item.is_file() and not item.is_symlink()
        ),
        key=lambda item: item.name.casefold()
    )


def validate_prefix(prefix):
    """Validate a Windows-compatible filename prefix."""
    if not prefix or prefix in {".", ".."}:
        return False, "Prefix cannot be empty or a dot."

    if any(char in INVALID_CHARACTERS for char in prefix):
        return False, "Prefix contains invalid filename characters."

    if prefix.endswith((" ", ".")):
        return False, "Prefix cannot end with a space or dot."

    if any(ord(char) < 32 for char in prefix):
        return False, "Prefix contains control characters."

    if prefix.split(".")[0].upper() in RESERVED_NAMES:
        return False, "Prefix uses a reserved Windows filename."

    return True, None


def generate_plan(files, prefix):
    """Generate old and new filenames without changing files."""
    return [
        (
            source,
            source.with_name(f"{prefix}_{number:03d}{source.suffix}")
        )
        for number, source in enumerate(files, start=1)
    ]



def check_conflicts(plan):
    """Check duplicate destinations and existing filename conflicts."""
    destinations = set()
    source_paths = {source for source, _ in plan}
    conflicts = []

    for source, destination in plan:
        key = destination.name.casefold()

        # Detect duplicate destination names.
        if key in destinations:
            conflicts.append(destination.name)
        else:
            destinations.add(key)

        # Detect destinations that already exist and are not
        # among the source files being renamed.
        if destination.exists() and destination not in source_paths:
            conflicts.append(destination.name)

    return sorted(set(conflicts), key=str.casefold)



def validate_plan(plan):
    """Check filename length and destination conflicts."""
    errors = []

    for source, destination in plan:
        if len(destination.name) > 255:
            errors.append(
                f"Filename exceeds 255 characters: {destination.name}"
            )

    return errors


def show_preview(plan):
    """Display proposed filename changes."""
    print("\n" + "=" * 65)
    print(APP_NAME, "-", VERSION)
    print("=" * 65)

    for source, destination in plan:
        print(f"{source.name}  -->  {destination.name}")

    print("=" * 65)
    print(f"Total files: {len(plan)}")


def rename_files(plan):
    """
    Rename files in two stages.
    Attempt rollback if an operation fails.
    """
    staged = []
    completed = []

    try:
        # Stage 1: Move sources to unique temporary names.
        for source, destination in plan:
            if source == destination:
                continue

            temporary = source.with_name(
                f".batch_renamer_{uuid.uuid4().hex}.tmp"
            )

            if temporary.exists():
                raise FileExistsError(
                    f"Temporary file already exists: {temporary.name}"
                )

            source.rename(temporary)
            staged.append((temporary, source, destination))

        # Stage 2: Move temporary files to destinations.
        for temporary, source, destination in staged:
            temporary.rename(destination)
            completed.append((destination, source))

        return True, len(completed), None

    except OSError as error:
        rollback_errors = []

        # Restore completed destination files.
        for current, original in reversed(completed):
            try:
                if current.exists() and not original.exists():
                    current.rename(original)
                elif current.exists():
                    rollback_errors.append(
                        f"Cannot restore {original.name}: original path exists."
                    )
            except OSError as rollback_error:
                rollback_errors.append(str(rollback_error))

        # Restore files still using temporary names.
        for temporary, original, destination in reversed(staged):
            try:
                if temporary.exists() and not original.exists():
                    temporary.rename(original)
                elif temporary.exists():
                    rollback_errors.append(
                        f"Cannot restore {original.name}: original path exists."
                    )
            except OSError as rollback_error:
                rollback_errors.append(str(rollback_error))

        details = str(error)

        if rollback_errors:
            details += "\nRollback issues:\n" + "\n".join(rollback_errors)

        return False, len(completed), details


def main():
    print(f"\nWelcome to {APP_NAME} v{VERSION}")

    folder = select_folder()

    if folder is None:
        print("Operation cancelled: no folder selected.")
        return

    print(f"\nSelected folder: {folder}")

    try:
        files = get_files(folder)
    except OSError as error:
        print(f"Unable to read selected folder: {error}")
        return

    if not files:
        print("No files found in the selected folder.")
        return

    print(f"Found {len(files)} files.")

    prefix = input("\nEnter your new filename prefix: ").strip()

    valid, reason = validate_prefix(prefix)

    if not valid:
        print(f"Invalid prefix: {reason}")
        return

    plan = generate_plan(files, prefix)

    errors = validate_plan(plan)

    if errors:
        print("\nOperation blocked:")
        for error in errors:
            print(f" - {error}")
        return

    conflicts = check_conflicts(plan)

    if conflicts:
        print("\nOperation blocked. Filename conflicts detected:")
        for name in conflicts:
            print(f" - {name}")
        print("\nNo files were renamed.")
        return

    show_preview(plan)

    confirmation = input(
        "\nDo you want to rename these files? (yes/no): "
    ).strip().casefold()

    if confirmation != "yes":
        print("Operation cancelled. No files were renamed.")
        return

    success, renamed_count, error = rename_files(plan)

    if success:
        print("\nRENAME OPERATION COMPLETED")
        print(f"Successfully renamed: {renamed_count} files")
        print(f"Folder: {folder}")
    else:
        print("\nRENAME OPERATION FAILED")
        print(f"Completed before error: {renamed_count} files")
        print(f"Error: {error}")

    print("\nThank you for using Python Batch Renamer!")


if __name__ == "__main__":
    main()
