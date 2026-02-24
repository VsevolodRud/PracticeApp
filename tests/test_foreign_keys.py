import unittest
import sqlite3
import tempfile
import os
import sys
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import Practice
from crud_extension import extend_with_crud


class TestForeignKeys(unittest.TestCase):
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

        # Patch messagebox in crud_extension (where it's used)
        self.patcher_msg = patch('crud_extension.messagebox')
        self.mock_msg = self.patcher_msg.start()
        self.addCleanup(self.patcher_msg.stop)

        # Patch center_dialog to avoid geometry operations
        self.patcher_center = patch('crud_extension.center_dialog')
        self.mock_center = self.patcher_center.start()
        self.addCleanup(self.patcher_center.stop)

        # Database
        self.temp_db = tempfile.NamedTemporaryFile(delete=False)
        self.temp_db.close()
        Practice.DB_FILE = self.temp_db.name

        self._create_full_schema()
        self._insert_base_data()

        self.app = Practice.PracticeApp(self.mock_tk)
        extend_with_crud(self.app)

        # Enable foreign keys on the app's connection (critical for tests)
        self.app.cursor.execute("PRAGMA foreign_keys = ON")
        self.app.conn.commit()

    def _create_full_schema(self):
        conn = sqlite3.connect(self.temp_db.name)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")
        cursor.execute('''
            CREATE TABLE Departments (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT)
        ''')
        cursor.execute('''
            CREATE TABLE Organizations (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT)
        ''')
        cursor.execute('''
            CREATE TABLE PracticeTypes (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT)
        ''')
        cursor.execute('''
            CREATE TABLE Students (id INTEGER PRIMARY KEY AUTOINCREMENT, full_name TEXT,
                                   department_id INTEGER, FOREIGN KEY(department_id) REFERENCES Departments(id))
        ''')
        cursor.execute('''
            CREATE TABLE Internships (id INTEGER PRIMARY KEY AUTOINCREMENT, student_id INTEGER,
                                      practice_type_id INTEGER, organization_id INTEGER,
                                      FOREIGN KEY(student_id) REFERENCES Students(id),
                                      FOREIGN KEY(practice_type_id) REFERENCES PracticeTypes(id),
                                      FOREIGN KEY(organization_id) REFERENCES Organizations(id))
        ''')
        conn.commit()
        conn.close()

    def _insert_base_data(self):
        conn = sqlite3.connect(self.temp_db.name)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO Departments (name) VALUES ('Math')")
        cursor.execute("INSERT INTO Organizations (name) VALUES ('Acme')")
        cursor.execute("INSERT INTO PracticeTypes (name) VALUES ('Summer')")
        cursor.execute("INSERT INTO Students (full_name, department_id) VALUES ('Alice', 1)")
        conn.commit()
        conn.close()

    def tearDown(self):
        self.app.conn.close()
        os.unlink(self.temp_db.name)

    def test_insert_valid_fk(self):
        """Insert a record with valid foreign keys should succeed."""
        self.app.cursor.execute('''
            INSERT INTO Internships (student_id, practice_type_id, organization_id)
            VALUES (1, 1, 1)
        ''')
        self.app.conn.commit()
        self.app.cursor.execute("SELECT COUNT(*) FROM Internships")
        self.assertEqual(self.app.cursor.fetchone()[0], 1)

    def test_insert_invalid_fk(self):
        """Insert with invalid student_id should raise IntegrityError."""
        with self.assertRaises(sqlite3.IntegrityError):
            self.app.cursor.execute('''
                INSERT INTO Internships (student_id, practice_type_id, organization_id)
                VALUES (999, 1, 1)
            ''')
            self.app.conn.commit()

    def test_delete_referenced_record(self):
        """Deleting a student that is referenced should raise IntegrityError."""
        self.app.cursor.execute('''
            INSERT INTO Internships (student_id, practice_type_id, organization_id)
            VALUES (1, 1, 1)
        ''')
        self.app.conn.commit()

        with self.assertRaises(sqlite3.IntegrityError):
            self.app.cursor.execute("DELETE FROM Students WHERE id=1")
            self.app.conn.commit()

    def test_get_related_data(self):
        """Test that related data loading returns correct display values."""
        fk_info = (None, None, 'Students', 'student_id', 'id', None, None, None)
        data = self.app.get_related_data(fk_info)
        self.assertEqual(data, {1: 'Alice'})

    def test_fk_cache(self):
        """Test that foreign key data is cached."""
        fk_info = (None, None, 'Students', 'student_id', 'id', None, None, None)
        data1 = self.app.get_related_data(fk_info)
        data2 = self.app.get_related_data(fk_info)
        self.assertIs(data1, data2)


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