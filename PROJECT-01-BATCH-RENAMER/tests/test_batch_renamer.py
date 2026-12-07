
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

# Add the project folder to Python's import path.
PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR))

import batch_renamer as app


class TestFileDiscovery(unittest.TestCase):

    def test_empty_folder_returns_empty_list(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)

            files = app.get_files(folder)

            self.assertEqual(files, [])

    def test_hidden_files_are_included(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            hidden_file = folder / ".hidden.txt"
            normal_file = folder / "normal.txt"

            hidden_file.write_text("Hidden content")
            normal_file.write_text("Normal content")

            files = app.get_files(folder)
            filenames = [file.name for file in files]

            self.assertIn(".hidden.txt", filenames)
            self.assertIn("normal.txt", filenames)

    def test_directories_are_excluded(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            subfolder = folder / "subfolder"
            subfolder.mkdir()

            files = app.get_files(folder)

            self.assertNotIn(subfolder, files)


class TestPrefixValidation(unittest.TestCase):

    def test_valid_prefix(self):
        valid, error = app.validate_prefix("CLIENT")

        self.assertTrue(valid)
        self.assertIsNone(error)

    def test_empty_prefix(self):
        valid, error = app.validate_prefix("")

        self.assertFalse(valid)
        self.assertIsNotNone(error)

    def test_invalid_characters(self):
        for prefix in ["SJ/TEST", "TEST?", "A:B", "FILE*"]:
            with self.subTest(prefix=prefix):
                valid, _error = app.validate_prefix(prefix)

                self.assertFalse(valid)

    def test_reserved_windows_names(self):
        for prefix in ["CON", "NUL", "PRN", "COM1", "LPT1"]:
            with self.subTest(prefix=prefix):
                valid, _error = app.validate_prefix(prefix)

                self.assertFalse(valid)

    def test_prefix_ending_with_dot_or_space(self):
        for prefix in ["CLIENT.", "CLIENT "]:
            with self.subTest(prefix=prefix):
                valid, _error = app.validate_prefix(prefix)

                self.assertFalse(valid)


class TestFilePlanning(unittest.TestCase):

    def test_generate_plan_preserves_extensions(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)

            files = [
                folder / "photo.jpg",
                folder / "report.pdf",
                folder / "data.csv",
            ]

            plan = app.generate_plan(files, "CLIENT")

            self.assertEqual(
                [destination.name for _, destination in plan],
                [
                    "CLIENT_001.jpg",
                    "CLIENT_002.pdf",
                    "CLIENT_003.csv",
                ],
            )

    def test_generate_plan_does_not_rename_files(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            original = folder / "example.txt"
            original.write_text("Sample data")

            app.generate_plan([original], "CLIENT")

            self.assertTrue(original.exists())
            self.assertFalse(
                (folder / "CLIENT_001.txt").exists()
            )


class TestConflictDetection(unittest.TestCase):

    def test_existing_destination_is_detected(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            source = folder / "example.txt"
            destination = folder / "CLIENT_001.txt"

            source.touch()
            destination.touch()

            plan = app.generate_plan([source], "CLIENT")
            conflicts = app.check_conflicts(plan)

            self.assertIn("CLIENT_001.txt", conflicts)

    def test_case_insensitive_duplicate_destinations(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            first = folder / "first.txt"
            second = folder / "second.txt"

            first.touch()
            second.touch()

            plan = [
                (first, folder / "CLIENT_001.txt"),
                (second, folder / "client_001.txt"),
            ]

            conflicts = app.check_conflicts(plan)

            self.assertEqual(len(conflicts), 1)
            self.assertEqual(
                conflicts[0].casefold(),
                "client_001.txt",
            )

    def test_duplicate_destination_names_are_detected(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            first = folder / "first.txt"
            second = folder / "second.txt"
            destination = folder / "CLIENT_001.txt"

            first.touch()
            second.touch()

            plan = [
                (first, destination),
                (second, destination),
            ]

            conflicts = app.check_conflicts(plan)

            self.assertIn("CLIENT_001.txt", conflicts)


class TestPlanValidation(unittest.TestCase):

    def test_filename_with_255_characters_is_allowed(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            source = folder / "source.txt"
            destination = folder / ("A" * 251 + ".txt")

            plan = [(source, destination)]
            errors = app.validate_plan(plan)

            self.assertEqual(errors, [])

    def test_filename_exceeding_255_characters_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            source = folder / "source.txt"
            destination = folder / ("A" * 252 + ".txt")

            plan = [(source, destination)]
            errors = app.validate_plan(plan)

            self.assertEqual(len(errors), 1)
            self.assertIn(
                "exceeds 255 characters",
                errors[0],
            )


class TestFileRenaming(unittest.TestCase):

    def test_successful_rename_preserves_content(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            source = folder / "example.txt"
            source.write_text("Important sample data")

            plan = app.generate_plan([source], "CLIENT")
            success, count, error = app.rename_files(plan)

            destination = folder / "CLIENT_001.txt"

            self.assertTrue(success)
            self.assertEqual(count, 1)
            self.assertIsNone(error)
            self.assertFalse(source.exists())
            self.assertEqual(
                destination.read_text(),
                "Important sample data",
            )

    def test_rename_failure_attempts_rollback(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)

            first = folder / "first.txt"
            second = folder / "second.txt"

            first.write_text("First file")
            second.write_text("Second file")

            plan = app.generate_plan([first, second], "CLIENT")

            original_rename = Path.rename
            destination_name = "CLIENT_002.txt"

            def controlled_rename(path, target):
                if (
                    path.name.startswith(".batch_renamer_")
                    and target.name == destination_name
                ):
                    raise OSError("Simulated rename failure")

                return original_rename(path, target)

            with patch.object(Path, "rename", controlled_rename):
                success, _count, error = app.rename_files(plan)

            self.assertFalse(success)
            self.assertIsNotNone(error)
            self.assertTrue(first.exists())
            self.assertTrue(second.exists())
            self.assertEqual(first.read_text(), "First file")
            self.assertEqual(second.read_text(), "Second file")


if __name__ == "__main__":
    unittest.main(verbosity=2)
