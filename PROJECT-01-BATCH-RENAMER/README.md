# Python Batch Renamer

A simple Python desktop application that renames multiple files in a selected folder using a consistent numbered naming pattern.

**Version:** 1.0.1  
**Language:** Python 3  
**Interface:** Tkinter GUI folder selection

## Features

- Select a folder using a graphical folder dialog.
- Automatically detect files in the selected folder.
- Rename multiple files using a custom prefix.
- Generate sequential filenames (for example, `REPORT_001.pdf`).
- Preserve original file extensions.
- Validate filenames against common Windows naming restrictions.
- Detect duplicate destination names and existing filename conflicts.
- Validate generated filename lengths.
- Preview proposed changes before execution.
- Require user confirmation before renaming.
- Use a two-phase rename process with rollback attempts if an error occurs.

## Project Structure

```text
PROJECT-01-BATCH-RENAMER/
|
|-- batch_renamer.py
|-- README.md
|-- .gitignore
|
`-- tests/
    `-- test_batch_renamer.py
```

Manual test data and the previous version backup are maintained locally and excluded from the GitHub release.

## Requirements

- Python 3.10 or later
- Tkinter (usually included with standard Python installations)

No external Python packages are required to run the application.

## How to Run

1. Clone or download this repository.
2. Open a terminal in the project directory.
3. Run:

```bash
python batch_renamer.py
```

4. Select the folder containing the files.
5. Enter a filename prefix.
6. Review the rename preview.
7. Confirm the operation to rename the files.

## Example

Suppose the selected folder contains:

```text
photo.jpg
report.pdf
notes.txt
```

If the user enters `PROJECT`, the proposed filenames will be:

```text
PROJECT_001.jpg
PROJECT_002.pdf
PROJECT_003.txt
```

The original file extensions are preserved.

## Running Automated Tests

The project includes a `unittest` test suite.

Run the tests from the project directory:

```bash
python -m unittest discover -s tests -v
```

### Current Test Results

- **17 automated tests passed**
- Ruff lint checks passed
- Python compilation check passed

## Code Quality

The project uses Ruff for Python linting.

Install Ruff if it is not already installed:

```bash
python -m pip install ruff
```

Run lint checks:

```bash
python -m ruff check batch_renamer.py tests/test_batch_renamer.py
```

Run Python compilation checks:

```bash
python -m compileall -q batch_renamer.py tests
```

## Limitations

- The application is designed for local file renaming on Windows.
- It does not rename files inside subfolders recursively.
- It does not provide a graphical undo feature.
- Rollback is attempted if a rename operation fails, but recovery cannot be guaranteed for every filesystem failure.
- Back up important files before performing bulk rename operations.

## Project Purpose

This project was developed to practise Python programming, file handling, input validation, exception handling, automated testing, and basic desktop application development.

## License

No license has been assigned yet. All rights reserved unless a license is added to this repository.

## Demo Video

https://github.com/user-attachments/assets/86ae8298-3e3c-4ef5-8240-269ac284c6a7

