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


class TestIntegration(unittest.TestCase):
    def setUp(self):
        # Patch Tkinter classes to avoid GUI creation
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

        # Database
        self.temp_db = tempfile.NamedTemporaryFile(delete=False)
        self.temp_db.close()
        Practice.DB_FILE = self.temp_db.name

        self._create_full_schema()
        self._insert_lookup_data()

        self.app = Practice.PracticeApp(self.mock_tk)
        extend_with_crud(self.app)

        # Turn off foreign key enforcement temporarily for setup (will be turned on later)
        self.app.cursor.execute("PRAGMA foreign_keys = OFF")

        # Mock treeviews (not used directly in this test but kept for completeness)
        self.app.treeviews = {}
        for table in self.app.tables:
            self.app.treeviews[table] = MagicMock()

    def _create_full_schema(self):
        conn = sqlite3.connect(self.temp_db.name)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")
        cursor.execute('''
            CREATE TABLE Departments (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, faculty TEXT)
        ''')
        cursor.execute('''
            CREATE TABLE Organizations (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT)
        ''')
        cursor.execute('''
            CREATE TABLE PracticeTypes (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, semester INTEGER, duration_weeks INTEGER)
        ''')
        cursor.execute('''
            CREATE TABLE Students (id INTEGER PRIMARY KEY AUTOINCREMENT, full_name TEXT, email TEXT, phone TEXT,
                                   course INTEGER, group_name TEXT, department_id INTEGER,
                                   FOREIGN KEY(department_id) REFERENCES Departments(id))
        ''')
        cursor.execute('''
            CREATE TABLE Supervisors (id INTEGER PRIMARY KEY AUTOINCREMENT, full_name TEXT, position TEXT,
                                      department_id INTEGER, FOREIGN KEY(department_id) REFERENCES Departments(id))
        ''')
        cursor.execute('''
            CREATE TABLE Mentors (id INTEGER PRIMARY KEY AUTOINCREMENT, full_name TEXT, position TEXT,
                                  email TEXT, phone TEXT, organization_id INTEGER,
                                  FOREIGN KEY(organization_id) REFERENCES Organizations(id))
        ''')
        cursor.execute('''
            CREATE TABLE Internships (id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER NOT NULL,
                                      practice_type_id INTEGER NOT NULL, organization_id INTEGER,
                                      mentor_id INTEGER, supervisor_id INTEGER,
                                      start_date TEXT, end_date TEXT, order_number TEXT,
                                      FOREIGN KEY(student_id) REFERENCES Students(id),
                                      FOREIGN KEY(practice_type_id) REFERENCES PracticeTypes(id),
                                      FOREIGN KEY(organization_id) REFERENCES Organizations(id),
                                      FOREIGN KEY(mentor_id) REFERENCES Mentors(id),
                                      FOREIGN KEY(supervisor_id) REFERENCES Supervisors(id))
        ''')
        cursor.execute('''
            CREATE TABLE DailyReports (id INTEGER PRIMARY KEY AUTOINCREMENT, internship_id INTEGER NOT NULL,
                                       date TEXT, work_done TEXT, hours_spent INTEGER,
                                       FOREIGN KEY(internship_id) REFERENCES Internships(id))
        ''')
        cursor.execute('''
            CREATE TABLE Reviews (id INTEGER PRIMARY KEY AUTOINCREMENT, internship_id INTEGER NOT NULL,
                                  mentor_review TEXT, mentor_grade INTEGER,
                                  supervisor_review TEXT, final_grade INTEGER,
                                  FOREIGN KEY(internship_id) REFERENCES Internships(id))
        ''')
        conn.commit()
        conn.close()

    def _insert_lookup_data(self):
        conn = sqlite3.connect(self.temp_db.name)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO Departments (name) VALUES ('Computer Science')")
        cursor.execute("INSERT INTO Organizations (name) VALUES ('Tech Corp')")
        cursor.execute("INSERT INTO PracticeTypes (name, semester, duration_weeks) VALUES ('Industrial Practice', 6, 8)")
        cursor.execute("INSERT INTO Supervisors (full_name, department_id) VALUES ('Prof. Johnson', 1)")
        cursor.execute("INSERT INTO Mentors (full_name, organization_id) VALUES ('Ms. Davis', 1)")
        conn.commit()
        conn.close()

    def tearDown(self):
        self.app.conn.close()
        os.unlink(self.temp_db.name)

    def _create_dialog_with_mocked_entries(self, table_name, record_id, field_values, fk_related_data=None):
        """
        Create an AddEditDialog, bypass its _build_form and _load_record,
        and manually set up dialog.entries with properly specced mocks.
        fk_related_data: dict mapping field name -> {id: display} for foreign keys.
        """
        if fk_related_data is None:
            fk_related_data = {}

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
                related_data = fk_related_data.get(name, {})  # must be id -> display
                dialog.entries[name] = (mock_combo, related_data)
            else:
                if 'TEXT' in type_.upper() or name in ['work_done', 'mentor_review', 'supervisor_review']:
                    mock_widget = MagicMock(spec=tk.Text)
                else:
                    mock_widget = MagicMock(spec=ttk.Entry)
                mock_widget.get.return_value = str(field_values.get(name, ''))
                dialog.entries[name] = mock_widget

        return dialog

    def test_integration(self):
        # Turn foreign keys back on for the test
        self.app.cursor.execute("PRAGMA foreign_keys = ON")
        self.app.conn.commit()

        # Predefined lookup mappings (id -> display)
        dept_map = {1: 'Computer Science'}
        practice_map = {1: 'Industrial Practice'}
        org_map = {1: 'Tech Corp'}
        mentor_map = {1: 'Ms. Davis'}
        supervisor_map = {1: 'Prof. Johnson'}

        # 1. Add a student
        student_dialog = self._create_dialog_with_mocked_entries(
            'Students', None,
            {'full_name': 'Ivan Petrov',
             'email': 'ivan@example.com',
             'phone': '+123456',
             'course': '3',
             'group_name': 'CS-31',
             'department_id': 'Computer Science'},
            fk_related_data={'department_id': dept_map}
        )
        student_dialog._save()

        self.app.cursor.execute("SELECT id FROM Students WHERE full_name='Ivan Petrov'")
        student_row = self.app.cursor.fetchone()
        self.assertIsNotNone(student_row)
        student_id = student_row[0]

        # Build student map dynamically after insertion (id -> display)
        student_map = {student_id: 'Ivan Petrov'}

        # 2. Add an internship
        internship_dialog = self._create_dialog_with_mocked_entries(
            'Internships', None,
            {'student_id': 'Ivan Petrov',
             'practice_type_id': 'Industrial Practice',
             'organization_id': 'Tech Corp',
             'mentor_id': 'Ms. Davis',
             'supervisor_id': 'Prof. Johnson',
             'start_date': '2025-06-01',
             'end_date': '2025-07-30',
             'order_number': 'ORD-001'},
            fk_related_data={
                'student_id': student_map,
                'practice_type_id': practice_map,
                'organization_id': org_map,
                'mentor_id': mentor_map,
                'supervisor_id': supervisor_map
            }
        )
        internship_dialog._save()

        self.app.cursor.execute("SELECT id FROM Internships WHERE student_id=?", (student_id,))
        internship_row = self.app.cursor.fetchone()
        self.assertIsNotNone(internship_row)
        internship_id = internship_row[0]

        # Build internship display string as it would appear in the combobox
        internship_display = f'Ivan Petrov - Tech Corp'  # matches format in _get_related_data

        # 3. Add a daily report
        daily_dialog = self._create_dialog_with_mocked_entries(
            'DailyReports', None,
            {'internship_id': internship_display,
             'date': '2025-06-15',
             'work_done': 'Installed software',
             'hours_spent': '8'},
            fk_related_data={'internship_id': {internship_id: internship_display}}
        )
        daily_dialog._save()

        self.app.cursor.execute("SELECT COUNT(*) FROM DailyReports WHERE internship_id=?", (internship_id,))
        self.assertEqual(self.app.cursor.fetchone()[0], 1)

        # 4. Add a review
        review_dialog = self._create_dialog_with_mocked_entries(
            'Reviews', None,
            {'internship_id': internship_display,
             'mentor_review': 'Good work',
             'mentor_grade': '5',
             'supervisor_review': 'Excellent',
             'final_grade': '5'},
            fk_related_data={'internship_id': {internship_id: internship_display}}
        )
        review_dialog._save()

        self.app.cursor.execute("SELECT COUNT(*) FROM Reviews WHERE internship_id=?", (internship_id,))
        self.assertEqual(self.app.cursor.fetchone()[0], 1)

        # 5. Try to delete student (should fail due to foreign key)
        with self.assertRaises(sqlite3.IntegrityError):
            self.app.cursor.execute("DELETE FROM Students WHERE id=?", (student_id,))
            self.app.conn.commit()

        # 6. Delete child records, then internship, then student
        self.app.cursor.execute("DELETE FROM DailyReports WHERE internship_id=?", (internship_id,))
        self.app.cursor.execute("DELETE FROM Reviews WHERE internship_id=?", (internship_id,))
        self.app.cursor.execute("DELETE FROM Internships WHERE id=?", (internship_id,))
        self.app.cursor.execute("DELETE FROM Students WHERE id=?", (student_id,))
        self.app.conn.commit()

        # Verify student is gone
        self.app.cursor.execute("SELECT id FROM Students WHERE id=?", (student_id,))
        self.assertIsNone(self.app.cursor.fetchone())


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