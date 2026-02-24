import unittest
import sqlite3
import tempfile
import os
import sys
import tkinter as tk
from tkinter import ttk
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import Practice
from crud_extension import extend_with_crud, AddEditDialog


class TestValidation(unittest.TestCase):
    def setUp(self):
        # Patch high-level GUI classes
        self.patcher_tk = patch('tkinter.Tk')
        self.mock_tk = self.patcher_tk.start()
        self.addCleanup(self.patcher_tk.stop)

        self.patcher_stringvar = patch('tkinter.StringVar')
        self.mock_stringvar = self.patcher_stringvar.start()
        self.addCleanup(self.patcher_stringvar.stop)

        self.patcher_notebook = patch('tkinter.ttk.Notebook')
        self.mock_notebook = self.patcher_notebook.start()
        self.addCleanup(self.patcher_notebook.stop)

        self.patcher_frame = patch('tkinter.ttk.Frame')
        self.mock_frame = self.patcher_frame.start()
        self.addCleanup(self.patcher_frame.stop)

        self.patcher_treeview = patch('tkinter.ttk.Treeview')
        self.mock_treeview = self.patcher_treeview.start()
        self.addCleanup(self.patcher_treeview.stop)

        self.patcher_scrollbar = patch('tkinter.ttk.Scrollbar')
        self.mock_scrollbar = self.patcher_scrollbar.start()
        self.addCleanup(self.patcher_scrollbar.stop)

        self.patcher_label = patch('tkinter.ttk.Label')
        self.mock_label = self.patcher_label.start()
        self.addCleanup(self.patcher_label.stop)

        # Patch messagebox in crud_extension
        self.patcher_msg = patch('crud_extension.messagebox')
        self.mock_msg = self.patcher_msg.start()
        self.addCleanup(self.patcher_msg.stop)

        # Patch center_dialog
        self.patcher_center = patch('crud_extension.center_dialog')
        self.mock_center = self.patcher_center.start()
        self.addCleanup(self.patcher_center.stop)

        # Patch Toplevel
        self.patcher_toplevel = patch('tkinter.Toplevel')
        self.mock_toplevel = self.patcher_toplevel.start()
        self.addCleanup(self.patcher_toplevel.stop)

        # Database
        self.temp_db = tempfile.NamedTemporaryFile(delete=False)
        self.temp_db.close()
        Practice.DB_FILE = self.temp_db.name

        self._create_schema()

        self.app = Practice.PracticeApp(self.mock_tk)
        extend_with_crud(self.app)

        # Turn off foreign keys (not needed for these tests)
        self.app.cursor.execute("PRAGMA foreign_keys = OFF")

        # Mock treeviews (unused here)
        self.app.treeviews = {}
        for table in self.app.tables:
            self.app.treeviews[table] = MagicMock()

    def _create_schema(self):
        """Create a test table with various data types."""
        conn = sqlite3.connect(self.temp_db.name)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")
        cursor.execute('''
            CREATE TABLE TestTable (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                age INTEGER,
                score REAL,
                start_date DATE
            )
        ''')
        conn.commit()
        conn.close()

    def tearDown(self):
        self.app.conn.close()
        os.unlink(self.temp_db.name)

    def _create_dialog_with_mocked_entries(self, table_name, record_id, field_values):
        """
        Create an AddEditDialog, bypass its _build_form and _load_record,
        and manually set up dialog.entries with properly specced mocks.
        """
        with patch.object(AddEditDialog, '_build_form', return_value=None), \
             patch.object(AddEditDialog, '_load_record', return_value=None):

            dialog = AddEditDialog(self.app, table_name, record_id)

        dialog.entries = {}
        columns_info = self.app.get_table_info(table_name)
        # No foreign keys in TestTable, so fk_map is empty

        for col in columns_info:
            cid, name, type_, notnull, dflt_value, pk = col
            if name == 'id' and pk == 1:
                continue

            # All fields are normal (no foreign keys)
            if 'TEXT' in type_.upper() or name in ['work_done', 'mentor_review', 'supervisor_review']:
                mock_widget = MagicMock(spec=tk.Text)
            else:
                mock_widget = MagicMock(spec=ttk.Entry)
            mock_widget.get.return_value = str(field_values.get(name, ''))
            dialog.entries[name] = mock_widget

        return dialog

    def test_required_field_missing(self):
        """Test that missing required field triggers error."""
        dialog = self._create_dialog_with_mocked_entries(
            'TestTable', None,
            {'name': '', 'age': '25', 'score': '3.5', 'start_date': '2025-01-01'}
        )
        dialog._save()
        self.mock_msg.showerror.assert_called_once()
        args, _ = self.mock_msg.showerror.call_args
        self.assertIn('обязательно', args[1])

    def test_integer_validation(self):
        """Test that integer field rejects non-integer input."""
        dialog = self._create_dialog_with_mocked_entries(
            'TestTable', None,
            {'name': 'Valid Name', 'age': 'not integer', 'score': '3.5', 'start_date': '2025-01-01'}
        )
        dialog._save()
        self.mock_msg.showerror.assert_called_once()
        self.assertIn('целым числом', self.mock_msg.showerror.call_args[0][1])

    def test_float_validation(self):
        """Test that real/float field accepts valid decimal."""
        dialog = self._create_dialog_with_mocked_entries(
            'TestTable', None,
            {'name': 'Valid Name', 'age': '25', 'score': '3.14', 'start_date': '2025-01-01'}
        )
        dialog._save()
        self.mock_msg.showerror.assert_not_called()  # Should succeed

    def test_date_validation(self):
        """Test that date field requires YYYY-MM-DD format."""
        dialog = self._create_dialog_with_mocked_entries(
            'TestTable', None,
            {'name': 'Valid Name', 'age': '25', 'score': '3.5', 'start_date': '2024-13-45'}
        )
        dialog._save()
        self.mock_msg.showerror.assert_called_once()
        self.assertIn('датой', self.mock_msg.showerror.call_args[0][1])


# Custom test result to print test name and result
class CustomTestResult(unittest.TextTestResult):
    def addSuccess(self, test):
        super().addSuccess(test)
        print(f"{test._testMethodName} - PASS")

    def addFailure(self, test, err):
        super().addFailure(test, err)
        print(f"{test._testMethodName} - FAIL")

    def addError(self, test, err):
        super().addError(test, err)
        print(f"{test._testMethodName} - ERROR")


class CustomTestRunner(unittest.TextTestRunner):
    def _makeResult(self):
        return CustomTestResult(self.stream, self.descriptions, self.verbosity)


if __name__ == '__main__':
    unittest.main(testRunner=CustomTestRunner(verbosity=0))