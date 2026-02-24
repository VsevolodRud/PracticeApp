import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox

DB_FILE = "practice.db"

def center_window(window, parent=None):
    """
    Центрирует окно на экране или относительно родительского окна.
    Добавьте эту функцию в начало файла Practice.py, после импортов.
    """
    window.update_idletasks()
    
    # Получаем размеры окна
    width = window.winfo_width()
    height = window.winfo_height()
    
    if parent and parent.winfo_exists():
        # Центрируем относительно родительского окна
        parent_x = parent.winfo_x()
        parent_y = parent.winfo_y()
        parent_width = parent.winfo_width()
        parent_height = parent.winfo_height()
        
        x = parent_x + (parent_width - width) // 2
        y = parent_y + (parent_height - height) // 2
    else:
        # Центрируем относительно экрана
        screen_width = window.winfo_screenwidth()
        screen_height = window.winfo_screenheight()
        
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
    
    window.geometry(f"+{x}+{y}")


def set_initial_geometry_centered(window, width, height):
    """
    Устанавливает начальный размер окна и центрирует его.
    Используется при создании главного окна.
    """
    window.geometry(f"{width}x{height}")
    center_window(window)

class PracticeApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Учёт практики студентов")
        set_initial_geometry_centered(self.root, 1200, 700)

        # Подключение к БД
        try:
            self.conn = sqlite3.connect(DB_FILE)
            self.conn.row_factory = sqlite3.Row
            self.cursor = self.conn.cursor()
        except sqlite3.Error as e:
            messagebox.showerror("Ошибка", f"Не удалось подключиться к БД:\n{e}")
            self.root.destroy()
            return

        # Конфигурация таблиц:
        self.table_config = {
            "Departments": (
                "SELECT id, name AS 'Название кафедры', faculty AS 'Факультет' FROM Departments",
                ["ID", "Название кафедры", "Факультет"]
            ),
            "Organizations": (
                """SELECT id, name AS 'Организация', inn AS 'ИНН', kpp AS 'КПП',
                          address AS 'Адрес', contact_person AS 'Контактное лицо'
                   FROM Organizations""",
                ["ID", "Организация", "ИНН", "КПП", "Адрес", "Контактное лицо"]
            ),
            "PracticeTypes": (
                """SELECT id, name AS 'Вид практики', semester AS 'Семестр',
                          duration_weeks AS 'Длительность (нед)' FROM PracticeTypes""",
                ["ID", "Вид практики", "Семестр", "Длительность (нед)"]
            ),
            "Students": (
                """SELECT Students.id, 
                          Students.full_name AS 'ФИО студента',
                          Students.email AS 'Email',
                          Students.phone AS 'Телефон',
                          Students.course AS 'Курс',
                          Students.group_name AS 'Группа',
                          Departments.name AS 'Кафедра',
                          Departments.faculty AS 'Факультет'
                   FROM Students
                   LEFT JOIN Departments ON Students.department_id = Departments.id""",
                ["ID", "ФИО студента", "Email", "Телефон", "Курс", "Группа", "Кафедра", "Факультет"]
            ),
            "Supervisors": (
                """SELECT Supervisors.id,
                          Supervisors.full_name AS 'Руководитель (вуз)',
                          Supervisors.position AS 'Должность',
                          Departments.name AS 'Кафедра',
                          Departments.faculty AS 'Факультет'
                   FROM Supervisors
                   LEFT JOIN Departments ON Supervisors.department_id = Departments.id""",
                ["ID", "Руководитель (вуз)", "Должность", "Кафедра", "Факультет"]
            ),
            "Mentors": (
                """SELECT Mentors.id,
                          Mentors.full_name AS 'Наставник (предприятие)',
                          Mentors.position AS 'Должность',
                          Mentors.email AS 'Email',
                          Mentors.phone AS 'Телефон',
                          Organizations.name AS 'Организация'
                   FROM Mentors
                   LEFT JOIN Organizations ON Mentors.organization_id = Organizations.id""",
                ["ID", "Наставник (предприятие)", "Должность", "Email", "Телефон", "Организация"]
            ),
            "Internships": (
                """SELECT Internships.id,
                          Students.full_name AS 'Студент',
                          PracticeTypes.name AS 'Вид практики',
                          Organizations.name AS 'Организация',
                          Mentors.full_name AS 'Наставник',
                          Supervisors.full_name AS 'Руководитель от вуза',
                          Internships.start_date AS 'Дата начала',
                          Internships.end_date AS 'Дата окончания',
                          Internships.order_number AS '№ приказа'
                   FROM Internships
                   LEFT JOIN Students ON Internships.student_id = Students.id
                   LEFT JOIN PracticeTypes ON Internships.practice_type_id = PracticeTypes.id
                   LEFT JOIN Organizations ON Internships.organization_id = Organizations.id
                   LEFT JOIN Mentors ON Internships.mentor_id = Mentors.id
                   LEFT JOIN Supervisors ON Internships.supervisor_id = Supervisors.id""",
                ["ID", "Студент", "Вид практики", "Организация", "Наставник",
                 "Руководитель (вуз)", "Дата начала", "Дата окончания", "№ приказа"]
            ),
            "DailyReports": (
                """SELECT DailyReports.id,
                          Students.full_name AS 'Студент',
                          DailyReports.date AS 'Дата',
                          DailyReports.work_done AS 'Выполненная работа',
                          DailyReports.hours_spent AS 'Часов'
                   FROM DailyReports
                   LEFT JOIN Internships ON DailyReports.internship_id = Internships.id
                   LEFT JOIN Students ON Internships.student_id = Students.id""",
                ["ID", "Студент", "Дата", "Выполненная работа", "Часов"]
            ),
            "Reviews": (
                """SELECT Reviews.id,
                          Students.full_name AS 'Студент',
                          PracticeTypes.name AS 'Вид практики',
                          Organizations.name AS 'Организация',
                          Reviews.mentor_review AS 'Отзыв наставника',
                          Reviews.mentor_grade AS 'Оценка наставника',
                          Reviews.supervisor_review AS 'Отзыв руководителя',
                          Reviews.final_grade AS 'Итоговая оценка'
                   FROM Reviews
                   LEFT JOIN Internships ON Reviews.internship_id = Internships.id
                   LEFT JOIN Students ON Internships.student_id = Students.id
                   LEFT JOIN PracticeTypes ON Internships.practice_type_id = PracticeTypes.id
                   LEFT JOIN Organizations ON Internships.organization_id = Organizations.id""",
                ["ID", "Студент", "Вид практики", "Организация", "Отзыв наставника",
                 "Оценка наставника", "Отзыв руководителя", "Итоговая оценка"]
            ),
        }

        # Порядок вкладок (ключи словаря)
        self.tables = list(self.table_config.keys())

        # Notebook
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.treeviews = {}

        # Создаём вкладки
        for table in self.tables:
            self._create_tab(table)

        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_change)

        # Статусная строка
        self.status_var = tk.StringVar(value="Готово")
        status_bar = ttk.Label(self.root, textvariable=self.status_var,
                               relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)

    def _create_tab(self, table_name):
        """Создаёт вкладку с Treeview."""
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text=self._get_display_name(table_name))
        frame.table_name = table_name

        tree_frame = ttk.Frame(frame)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        vsb = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        hsb = ttk.Scrollbar(tree_frame, orient=tk.HORIZONTAL)
        hsb.pack(side=tk.BOTTOM, fill=tk.X)

        tree = ttk.Treeview(
            tree_frame,
            show='headings',
            yscrollcommand=vsb.set,
            xscrollcommand=hsb.set
        )
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        vsb.config(command=tree.yview)
        hsb.config(command=tree.xview)

        self.treeviews[table_name] = tree

    def _get_display_name(self, table_name):
        """Перевод названий вкладок."""
        names = {
            "Departments": "Кафедры",
            "Organizations": "Организации",
            "PracticeTypes": "Виды практики",
            "Students": "Студенты",
            "Supervisors": "Руководители (вуз)",
            "Mentors": "Наставники",
            "Internships": "Практика",
            "DailyReports": "Дневник практики",
            "Reviews": "Отзывы и оценки"
        }
        return names.get(table_name, table_name)

    def _auto_size_columns(self, tree, rows, headers):
        """
        Автоматически подбирает ширину колонок на основе содержимого.
        Добавьте этот метод в класс PracticeApp после метода _get_display_name.
        """
        # Минимальная и максимальная ширина колонки
        MIN_WIDTH = 80
        MAX_WIDTH = 400
        PADDING = 20  # Отступ для красоты
        
        for i, header in enumerate(headers):
            # Начинаем с ширины заголовка
            max_width = len(str(header)) * 8  # Приблизительная ширина символа
            
            # Проверяем ширину данных в колонке (первые 50 строк для скорости)
            for row in rows[:50]:
                if i < len(row):
                    cell_value = str(row[i]) if row[i] is not None else ""
                    # Учитываем длину строки, но ограничиваем разумными пределами
                    cell_width = min(len(cell_value) * 8, MAX_WIDTH)
                    max_width = max(max_width, cell_width)
            
            # Применяем ограничения
            final_width = max(min(max_width + PADDING, MAX_WIDTH), MIN_WIDTH)
            tree.column(i, width=final_width, minwidth=MIN_WIDTH, anchor=tk.W, stretch=True)

    def on_tab_change(self, event):
        """При смене вкладки загружаем данные."""
        current_tab = self.notebook.nametowidget(self.notebook.select())
        table_name = getattr(current_tab, "table_name", None)
        if table_name:
            self.load_table_data(table_name)
    
    def load_table_data(self, table_name):
        """Выполняет сконфигурированный запрос и обновляет Treeview."""
        tree = self.treeviews.get(table_name)
        if not tree:
            return
        if hasattr(self, 'fk_cache'):
            self.fk_cache.clear()
        # Получаем конфигурацию для таблицы
        config = self.table_config.get(table_name)
        if not config:
            messagebox.showerror("Ошибка", f"Нет конфигурации для таблицы {table_name}")
            return

        sql_query, russian_headers = config

        try:
            # Очищаем
            tree.delete(*tree.get_children())
            tree["columns"] = ()

            # Выполняем запрос
            self.cursor.execute(sql_query + " LIMIT 500")
            rows = self.cursor.fetchall()

            if not rows:
                self.status_var.set(f"Таблица '{self._get_display_name(table_name)}' не содержит записей")
                return

            # Устанавливаем колонки
            tree["columns"] = list(range(len(russian_headers)))
            self._auto_size_columns(tree, rows, russian_headers)
            for i, header in enumerate(russian_headers):
                tree.heading(i, text=header, anchor=tk.W)

            # Заполняем данными
            for row in rows:
                # Преобразуем sqlite3.Row в список значений в порядке колонок запроса
                values = list(row)
                tree.insert("", tk.END, values=values)

            self.status_var.set(f"{self._get_display_name(table_name)}: {len(rows)} записей")

        except sqlite3.Error as e:
            messagebox.showerror("Ошибка БД", f"Таблица {table_name}:\n{e}")
            self.status_var.set("Ошибка загрузки")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Неизвестная ошибка:\n{e}")
            self.status_var.set("Ошибка")

    def __del__(self):
        if hasattr(self, 'conn'):
            self.conn.close()


if __name__ == "__main__":
    root = tk.Tk()
    app = PracticeApp(root)
    
    # Подключаем CRUD-расширение
    try:
        from crud_extension import extend_with_crud
        extend_with_crud(app)
    except ImportError:
        print("Модуль crud_extension не найден. Приложение работает без CRUD.")

    root.mainloop()
