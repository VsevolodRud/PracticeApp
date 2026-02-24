import unittest
import sqlite3
import tempfile
import os
import sys
from unittest.mock import patch, MagicMock, call

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import Practice
from crud_extension import extend_with_crud


class TestSorting(unittest.TestCase):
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

        # Patch center_dialog (optional, but safe)
        self.patcher_center = patch('crud_extension.center_dialog')
        self.mock_center = self.patcher_center.start()
        self.addCleanup(self.patcher_center.stop)

        # Database
        self.temp_db = tempfile.NamedTemporaryFile(delete=False)
        self.temp_db.close()
        Practice.DB_FILE = self.temp_db.name

        self._create_schema()
        self._insert_test_data()

        self.app = Practice.PracticeApp(self.mock_tk)
        extend_with_crud(self.app)

        # Replace treeview with a mock we control
        self.mock_tree = MagicMock()
        self.app.treeviews['Students'] = self.mock_tree

        # Set up table configuration
        self.app.table_config = {
            'Students': (
                "SELECT id, full_name, course FROM Students",
                ["ID", "ФИО студента", "Курс"]
            )
        }
        self.app.tables = ['Students']
        # crud_panels is used by sort_table; we can leave it empty or add a dummy
        self.app.crud_panels = {}

    def _create_schema(self):
        conn = sqlite3.connect(self.temp_db.name)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE Students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT,
                course INTEGER
            )
        ''')
        conn.commit()
        conn.close()

    def _insert_test_data(self):
        conn = sqlite3.connect(self.temp_db.name)
        cursor = conn.cursor()
        data = [('Charlie', 2), ('Alice', 3), ('Bob', 1)]
        for name, course in data:
            cursor.execute("INSERT INTO Students (full_name, course) VALUES (?, ?)", (name, course))
        conn.commit()
        conn.close()

    def tearDown(self):
        self.app.conn.close()
        os.unlink(self.temp_db.name)

    def test_sort_by_name_ascending(self):
        """Sort by full_name ascending."""
        self.app.sort_table('Students', 'ФИО студента', 'По возрастанию')

        # Verify tree was cleared
        self.mock_tree.delete.assert_called_once_with(*self.mock_tree.get_children())

        # Collect inserted values
        inserted_values = []
        for call_args in self.mock_tree.insert.call_args_list:
            args, kwargs = call_args
            # insert called with positional (parent, index) and keyword 'values'
            self.assertIn('values', kwargs)
            inserted_values.append(kwargs['values'])

        # Expected order by full_name: Alice, Bob, Charlie
        expected = [
            [1, 'Alice', 3],   # id may vary, but order by full_name
            [2, 'Bob', 1],
            [3, 'Charlie', 2]
        ]
        # We only care about the order of full_name and course
        for i, values in enumerate(inserted_values):
            self.assertEqual(values[1], expected[i][1])  # full_name
            self.assertEqual(values[2], expected[i][2])  # course

    def test_sort_by_name_descending(self):
        """Sort by full_name descending."""
        self.app.sort_table('Students', 'ФИО студента', 'По убыванию')

        self.mock_tree.delete.assert_called_once()
        inserted_values = []
        for call_args in self.mock_tree.insert.call_args_list:
            args, kwargs = call_args
            inserted_values.append(kwargs['values'])

        # Expected order by full_name descending: Charlie, Bob, Alice
        expected = [
            [3, 'Charlie', 2],
            [2, 'Bob', 1],
            [1, 'Alice', 3]
        ]
        for i, values in enumerate(inserted_values):
            self.assertEqual(values[1], expected[i][1])
            self.assertEqual(values[2], expected[i][2])

    def test_sort_by_course_ascending(self):
        """Sort by course ascending."""
        self.app.sort_table('Students', 'Курс', 'По возрастанию')

        self.mock_tree.delete.assert_called_once()
        inserted_values = []
        for call_args in self.mock_tree.insert.call_args_list:
            args, kwargs = call_args
            inserted_values.append(kwargs['values'])

        # Expected order by course: Bob (1), Charlie (2), Alice (3)
        expected = [
            [2, 'Bob', 1],
            [3, 'Charlie', 2],
            [1, 'Alice', 3]
        ]
        for i, values in enumerate(inserted_values):
            self.assertEqual(values[1], expected[i][1])
            self.assertEqual(values[2], expected[i][2])

    def test_sort_no_column_selected(self):
        """Test sort with no column selected shows warning."""
        self.app.sort_table('Students', '', 'По возрастанию')
        self.mock_msg.showwarning.assert_called_once()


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