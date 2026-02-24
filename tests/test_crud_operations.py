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


class TestCrudOperations(unittest.TestCase):
    def setUp(self):
        # Patch high-level GUI classes only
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

        # Patch center_dialog to avoid geometry operations
        self.patcher_center = patch('crud_extension.center_dialog')
        self.mock_center = self.patcher_center.start()
        self.addCleanup(self.patcher_center.stop)

        # Patch Toplevel
        self.patcher_toplevel = patch('tkinter.Toplevel')
        self.mock_toplevel = self.patcher_toplevel.start()
        self.addCleanup(self.patcher_toplevel.stop)

        # Database setup
        self.temp_db = tempfile.NamedTemporaryFile(delete=False)
        self.temp_db.close()
        Practice.DB_FILE = self.temp_db.name

        self._create_schema()
        self._insert_test_data()

        self.app = Practice.PracticeApp(self.mock_tk)
        extend_with_crud(self.app)

        # Turn off foreign key enforcement for simplicity
        self.app.cursor.execute("PRAGMA foreign_keys = OFF")

        # Replace treeviews with plain mocks
        self.app.treeviews = {}
        for table in self.app.tables:
            mock_tree = MagicMock()
            mock_tree.selection.return_value = []
            self.app.treeviews[table] = mock_tree

    def _create_schema(self):
        """Create minimal schema with required tables."""
        conn = sqlite3.connect(self.temp_db.name)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")
        cursor.execute('''
            CREATE TABLE Departments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT
            )
        ''')
        cursor.execute('''
            CREATE TABLE Organizations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT
            )
        ''')
        cursor.execute('''
            CREATE TABLE PracticeTypes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT
            )
        ''')
        cursor.execute('''
            CREATE TABLE Students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                department_id INTEGER,
                FOREIGN KEY(department_id) REFERENCES Departments(id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE Supervisors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT,
                department_id INTEGER,
                FOREIGN KEY(department_id) REFERENCES Departments(id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE Mentors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT,
                organization_id INTEGER,
                FOREIGN KEY(organization_id) REFERENCES Organizations(id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE Internships (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER,
                practice_type_id INTEGER,
                organization_id INTEGER,
                mentor_id INTEGER,
                supervisor_id INTEGER,
                FOREIGN KEY(student_id) REFERENCES Students(id),
                FOREIGN KEY(practice_type_id) REFERENCES PracticeTypes(id),
                FOREIGN KEY(organization_id) REFERENCES Organizations(id),
                FOREIGN KEY(mentor_id) REFERENCES Mentors(id),
                FOREIGN KEY(supervisor_id) REFERENCES Supervisors(id)
            )
        ''')
        conn.commit()
        conn.close()

    def _insert_test_data(self):
        """Insert initial data for tests."""
        conn = sqlite3.connect(self.temp_db.name)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO Departments (name) VALUES ('Test Dept')")
        cursor.execute("INSERT INTO Organizations (name) VALUES ('Test Org')")
        cursor.execute("INSERT INTO PracticeTypes (name) VALUES ('Test Practice')")
        cursor.execute("INSERT INTO Students (full_name, department_id) VALUES ('John Doe', 1)")
        cursor.execute("INSERT INTO Supervisors (full_name, department_id) VALUES ('Dr. Smith', 1)")
        cursor.execute("INSERT INTO Mentors (full_name, organization_id) VALUES ('Jane Mentor', 1)")
        conn.commit()
        conn.close()

    def tearDown(self):
        self.app.conn.close()
        os.unlink(self.temp_db.name)

    def _create_dialog_with_mocked_entries(self, table_name, record_id, field_values):
        """
        Create an AddEditDialog, bypass its _build_form and _load_record,
        and manually set up dialog.entries with mocks that have proper spec.
        """
        with patch.object(AddEditDialog, '_build_form', return_value=None), \
             patch.object(AddEditDialog, '_load_record', return_value=None):

            dialog = AddEditDialog(self.app, table_name, record_id)

        dialog.entries = {}
        columns_info = self.app.get_table_info(table_name)
        fk_map = dialog.fk_map

        for col in columns_info:
            cid, name, type_, notnull, dflt_value, pk = col
            if name == 'id' and pk == 1:
                continue

            if name in fk_map:
                mock_combo = MagicMock(spec=ttk.Combobox)
                mock_combo.get.return_value = str(field_values.get(name, ''))
                related_data = {1: 'Test Dept'}  # dummy; will be replaced by mock in test
                dialog.entries[name] = (mock_combo, related_data)
            else:
                if 'TEXT' in type_.upper() or name in ['work_done', 'mentor_review', 'supervisor_review']:
                    mock_widget = MagicMock(spec=tk.Text)
                else:
                    mock_widget = MagicMock(spec=ttk.Entry)
                mock_widget.get.return_value = str(field_values.get(name, ''))
                dialog.entries[name] = mock_widget

        return dialog

    def test_add_record(self):
        """Test adding a new record via dialog."""
        tree_mock = self.app.treeviews['Students']
        tree_mock.selection.return_value = []

        with patch.object(self.app, 'get_related_data') as mock_get_related:
            mock_get_related.return_value = {1: 'Test Dept'}

            dialog = self._create_dialog_with_mocked_entries(
                'Students', None,
                {'full_name': 'New Student', 'department_id': 'Test Dept'}
            )

            dialog._save()

        self.app.cursor.execute("SELECT * FROM Students WHERE full_name=?", ('New Student',))
        row = self.app.cursor.fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row['full_name'], 'New Student')
        self.assertEqual(row['department_id'], 1)

    def test_edit_record(self):
        """Test editing an existing record."""
        tree_mock = self.app.treeviews['Students']
        tree_mock.selection.return_value = ['I001']
        tree_mock.item.return_value = {'values': [1, 'John Doe', 1]}

        with patch.object(self.app, 'get_related_data') as mock_get_related:
            mock_get_related.return_value = {1: 'Test Dept'}

            dialog = self._create_dialog_with_mocked_entries(
                'Students', 1,
                {'full_name': 'Edited Name', 'department_id': 'Test Dept'}
            )

            dialog._save()

        self.app.cursor.execute("SELECT full_name FROM Students WHERE id=1")
        self.assertEqual(self.app.cursor.fetchone()[0], 'Edited Name')

    def test_delete_record(self):
        """Test deleting a record."""
        self.mock_msg.askyesno.return_value = True
        self.mock_msg.showerror.reset_mock()

        tree_mock = self.app.treeviews['Students']
        tree_mock.selection.return_value = ['I001']
        tree_mock.item.return_value = {'values': [1, 'John Doe', 1]}

        self.app.delete_record('Students')

        self.mock_msg.showerror.assert_not_called()

        # Verify deletion from database
        self.app.cursor.execute("SELECT * FROM Students WHERE id=1")
        self.assertIsNone(self.app.cursor.fetchone())

        # Verify treeview interactions
        tree_mock.selection.assert_called_once()
        tree_mock.item.assert_called_once_with('I001')

    def test_delete_record_no_selection(self):
        """Test delete with no selection shows warning."""
        tree_mock = self.app.treeviews['Students']
        tree_mock.selection.return_value = []

        self.app.delete_record('Students')

        self.mock_msg.showwarning.assert_called_once()
        tree_mock.selection.assert_called_once()

        # Verify record still exists
        self.app.cursor.execute("SELECT COUNT(*) FROM Students")
        count = self.app.cursor.fetchone()[0]
        self.assertEqual(count, 1)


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