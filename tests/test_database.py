import unittest
import sqlite3
import tempfile
import os
import sys
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import Practice
from crud_extension import extend_with_crud


class TestDatabase(unittest.TestCase):
    def setUp(self):
        # Patch all Tkinter classes to avoid GUI creation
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

        self.patcher_msg = patch('tkinter.messagebox')
        self.mock_msg = self.patcher_msg.start()
        self.addCleanup(self.patcher_msg.stop)

        # Create a temporary database file
        self.temp_db = tempfile.NamedTemporaryFile(delete=False)
        self.temp_db.close()
        Practice.DB_FILE = self.temp_db.name

        # Create schema using a temporary connection (just to set up tables)
        self._create_schema()

        # Create app instance (GUI is mocked)
        self.app = Practice.PracticeApp(self.mock_tk)
        extend_with_crud(self.app)

        # Enable foreign keys on the app's connection (required for constraint tests)
        self.app.cursor.execute("PRAGMA foreign_keys = ON")

    def _create_schema(self):
        """Create the required tables with proper columns and foreign keys."""
        conn = sqlite3.connect(self.temp_db.name)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")

        cursor.execute('''
            CREATE TABLE Departments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                faculty TEXT
            )
        ''')
        cursor.execute('''
            CREATE TABLE Organizations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                inn TEXT,
                kpp TEXT,
                address TEXT,
                contact_person TEXT
            )
        ''')
        cursor.execute('''
            CREATE TABLE PracticeTypes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                semester INTEGER,
                duration_weeks INTEGER
            )
        ''')
        cursor.execute('''
            CREATE TABLE Students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT,
                phone TEXT,
                course INTEGER,
                group_name TEXT,
                department_id INTEGER,
                FOREIGN KEY (department_id) REFERENCES Departments(id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE Supervisors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                position TEXT,
                department_id INTEGER,
                FOREIGN KEY (department_id) REFERENCES Departments(id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE Mentors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                position TEXT,
                email TEXT,
                phone TEXT,
                organization_id INTEGER,
                FOREIGN KEY (organization_id) REFERENCES Organizations(id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE Internships (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                practice_type_id INTEGER NOT NULL,
                organization_id INTEGER,
                mentor_id INTEGER,
                supervisor_id INTEGER,
                start_date TEXT,
                end_date TEXT,
                order_number TEXT,
                FOREIGN KEY (student_id) REFERENCES Students(id),
                FOREIGN KEY (practice_type_id) REFERENCES PracticeTypes(id),
                FOREIGN KEY (organization_id) REFERENCES Organizations(id),
                FOREIGN KEY (mentor_id) REFERENCES Mentors(id),
                FOREIGN KEY (supervisor_id) REFERENCES Supervisors(id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE DailyReports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                internship_id INTEGER NOT NULL,
                date TEXT,
                work_done TEXT,
                hours_spent INTEGER,
                FOREIGN KEY (internship_id) REFERENCES Internships(id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE Reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                internship_id INTEGER NOT NULL,
                mentor_review TEXT,
                mentor_grade INTEGER,
                supervisor_review TEXT,
                final_grade INTEGER,
                FOREIGN KEY (internship_id) REFERENCES Internships(id)
            )
        ''')
        conn.commit()
        conn.close()

    def tearDown(self):
        self.app.conn.close()
        os.unlink(self.temp_db.name)

    def test_connection(self):
        """Test that database connection is established."""
        self.assertIsNotNone(self.app.conn)
        self.assertIsNotNone(self.app.cursor)

    def test_tables_exist(self):
        """Verify that all expected tables exist."""
        self.app.cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = {row[0] for row in self.app.cursor.fetchall()}
        expected = {'Departments', 'Organizations', 'PracticeTypes', 'Students',
                    'Supervisors', 'Mentors', 'Internships', 'DailyReports', 'Reviews'}
        self.assertTrue(expected.issubset(tables))

    def test_foreign_keys_enabled(self):
        """Check that foreign key support is enabled."""
        self.app.cursor.execute("PRAGMA foreign_keys")
        self.assertEqual(self.app.cursor.fetchone()[0], 1)

    def test_foreign_key_constraints(self):
        """Insert invalid foreign key and expect failure."""
        with self.assertRaises(sqlite3.IntegrityError):
            self.app.cursor.execute("INSERT INTO Students (full_name, department_id) VALUES (?, ?)",
                                    ('Test Student', 999))
            self.app.conn.commit()

    def test_get_table_info(self):
        """Test that get_table_info returns correct column list."""
        info = self.app.get_table_info('Students')
        self.assertIsInstance(info, list)
        self.assertTrue(len(info) > 0)
        # Check for id column
        self.assertTrue(any(col[1] == 'id' for col in info))

    def test_get_foreign_keys(self):
        """Test that foreign keys are correctly retrieved."""
        fks = self.app.get_foreign_keys('Internships')
        self.assertTrue(len(fks) >= 5)  # Internships has 5 foreign keys
        # Check a specific FK
        self.assertTrue(any(fk[3] == 'student_id' for fk in fks))


# Custom test result class to print test name and result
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


# Custom test runner using the custom result class
class CustomTestRunner(unittest.TextTestRunner):
    def _makeResult(self):
        return CustomTestResult(self.stream, self.descriptions, self.verbosity)


if __name__ == '__main__':
    # Run tests with custom runner to get the desired output
    unittest.main(testRunner=CustomTestRunner(verbosity=0))
