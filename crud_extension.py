"""
Модуль расширения для приложения PracticeApp.
Добавляет CRUD-операции и сортировку на вкладках.
Подключается к основному приложению через функцию extend_with_crud().
"""

import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime

def center_dialog(dialog, parent):
    """
    Центрирует диалоговое окно относительно родительского.
    Добавьте в начало crud_extension.py после импортов.
    """
    dialog.update_idletasks()
    
    # Получаем размеры
    dialog_width = dialog.winfo_width()
    dialog_height = dialog.winfo_height()
    
    parent_x = parent.winfo_x()
    parent_y = parent.winfo_y()
    parent_width = parent.winfo_width()
    parent_height = parent.winfo_height()
    
    # Вычисляем позицию
    x = parent_x + (parent_width - dialog_width) // 2
    y = parent_y + (parent_height - dialog_height) // 2
    
    dialog.geometry(f"+{x}+{y}")

def extend_with_crud(app):
    """
    Расширяет существующий экземпляр PracticeApp методами CRUD.
    """
    # --- Добавляем новые атрибуты ---
    app.crud_panels = {}          # словарь {table_name: frame_crud}
    app.table_schemas = {}        # кэш схем таблиц
    app.fk_cache = {}            # кэш данных для внешних ключей

    # --- Привязываем методы к экземпляру приложения ---
    app.create_crud_panel = _create_crud_panel.__get__(app)
    app.get_table_info = _get_table_info.__get__(app)
    app.get_foreign_keys = _get_foreign_keys.__get__(app)
    app.get_related_data = _get_related_data.__get__(app)
    app.add_record = _add_record.__get__(app)
    app.edit_record = _edit_record.__get__(app)
    app.delete_record = _delete_record.__get__(app)
    app.sort_table = _sort_table.__get__(app)

    # --- Создаём CRUD-панели для каждой существующей вкладки ---
    for table_name in app.tables:
        tab_frame = None
        # Ищем фрейм вкладки по имени таблицы (он хранится в notebook)
        for child in app.notebook.winfo_children():
            if isinstance(child, ttk.Frame) and getattr(child, "table_name", None) == table_name:
                tab_frame = child
                break
        if tab_frame:
            app.create_crud_panel(table_name, tab_frame)

    print("[CRUD] Панели управления добавлены на все вкладки.")


# ---------------------------------------------------------------------
#                      ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ
# ---------------------------------------------------------------------
def _get_table_info(self, table_name):
    """Возвращает список колонок таблицы: (cid, name, type, notnull, dflt_value, pk)"""
    if table_name not in self.table_schemas:
        try:
            self.cursor.execute(f"PRAGMA table_info({table_name})")
            self.table_schemas[table_name] = self.cursor.fetchall()
        except sqlite3.Error as e:
            messagebox.showerror("Ошибка", f"Не удалось получить схему таблицы {table_name}:\n{e}")
            return []
    return self.table_schemas[table_name]


def _get_foreign_keys(self, table_name):
    """Возвращает список внешних ключей: (id, seq, table, from, to, on_update, on_delete, match)"""
    try:
        self.cursor.execute(f"PRAGMA foreign_key_list({table_name})")
        return self.cursor.fetchall()
    except sqlite3.Error:
        return []


def _get_related_data(self, fk_info):
    """
    Для внешнего ключа возвращает словарь {id: display_name}
    fk_info - кортеж из PRAGMA foreign_key_list
    """
    ref_table = fk_info[2]   # имя связанной таблицы
    from_col = fk_info[3]    # колонка в текущей таблице (FK)
    to_col = fk_info[4]      # колонка в связанной таблице (обычно id)

    cache_key = f"{ref_table}_{to_col}"
    if cache_key in self.fk_cache:
        return self.fk_cache[cache_key]
    # Специальная обработка для Internships (Практика)
    if ref_table == "Internships":
        query = """
            SELECT i.id, 
                   s.full_name || ' - ' || COALESCE(o.name, 'Без организации') as display
            FROM Internships i
            LEFT JOIN Students s ON i.student_id = s.id
            LEFT JOIN Organizations o ON i.organization_id = o.id
            ORDER BY s.full_name
        """
        try:
            self.cursor.execute(query)
            rows = self.cursor.fetchall()
            data = {row[0]: row[1] for row in rows}
            self.fk_cache[cache_key] = data
            return data
        except sqlite3.Error as e:
            print(f"Ошибка загрузки данных о практике: {e}")
            return {}
    # Ищем подходящее текстовое поле для отображения
    ref_info = self.get_table_info(ref_table)
    display_col = None
    for col in ref_info:
        col_name = col[1]
        # Предпочтительные имена: name, full_name, title
        if col_name.lower() in ("name", "full_name", "title", "название"):
            display_col = col_name
            break
    if not display_col:
        # Если нет явного имени, берём второе текстовое поле (после id)
        for col in ref_info:
            if col[1] != to_col and 'CHAR' in col[2].upper():
                display_col = col[1]
                break
    if not display_col:
        display_col = to_col  # на крайний случай показываем id

    query = f"SELECT {to_col}, {display_col} FROM {ref_table} ORDER BY 2"
    try:
        self.cursor.execute(query)
        rows = self.cursor.fetchall()
        data = {row[0]: row[1] for row in rows}
        self.fk_cache[cache_key] = data
        return data
    except sqlite3.Error as e:
        print(f"Ошибка загрузки связанных данных: {e}")
        return {}


# ---------------------------------------------------------------------
#                      ПЕРЕВОДЫ НАЗВАНИЙ ПОЛЕЙ
# ---------------------------------------------------------------------
def _get_column_translation(column_name, table_name=None):
    """Возвращает русский перевод названия колонки"""
    translations = {
        # Общие поля
        'id': 'ID',
        'name': 'Название',
        'full_name': 'ФИО',
        'title': 'Название',
        'email': 'Email',
        'phone': 'Телефон',
        'address': 'Адрес',
        'inn': 'ИНН',
        'kpp': 'КПП',
        'contact_person': 'Контактное лицо',
        
        # Departments
        'faculty': 'Факультет',
        'department_id': 'Кафедра',
        
        # Students
        'course': 'Курс',
        'group_name': 'Группа',
        
        # PracticeTypes
        'semester': 'Семестр',
        'duration_weeks': 'Длительность (нед)',
        
        # Supervisors & Mentors
        'position': 'Должность',
        'organization_id': 'Организация',
        
        # Internships
        'student_id': 'Студент',
        'practice_type_id': 'Вид практики',
        'mentor_id': 'Наставник',
        'supervisor_id': 'Руководитель от вуза',
        'start_date': 'Дата начала',
        'end_date': 'Дата окончания',
        'order_number': '№ приказа',
        
        # DailyReports
        'internship_id': 'Практика',
        'date': 'Дата',
        'work_done': 'Выполненная работа',
        'hours_spent': 'Часов',
        
        # Reviews
        'mentor_review': 'Отзыв наставника',
        'mentor_grade': 'Оценка наставника',
        'supervisor_review': 'Отзыв руководителя',
        'final_grade': 'Итоговая оценка',
    }
    return translations.get(column_name, column_name)


def _get_table_name_russian(table_name):
    """Возвращает русское название таблицы"""
    translations = {
        'Departments': 'Кафедры',
        'Organizations': 'Организации',
        'PracticeTypes': 'Виды практики',
        'Students': 'Студенты',
        'Supervisors': 'Руководители (вуз)',
        'Mentors': 'Наставники',
        'Internships': 'Практика (назначения)',
        'DailyReports': 'Дневник практики',
        'Reviews': 'Отзывы и оценки',
    }
    return translations.get(table_name, table_name)


# ---------------------------------------------------------------------
#                      СОЗДАНИЕ ПАНЕЛИ УПРАВЛЕНИЯ
# ---------------------------------------------------------------------
def _create_crud_panel(self, table_name, parent_frame):
    """Добавляет панель с кнопками и сортировкой под Treeview"""
    # Если панель уже есть, не создаём повторно
    if table_name in self.crud_panels:
        return

    panel = ttk.Frame(parent_frame)
    panel.pack(fill=tk.X, padx=5, pady=5)

    # Кнопки
    btn_add = ttk.Button(panel, text="➕ Добавить",
                         command=lambda: self.add_record(table_name))
    btn_add.pack(side=tk.LEFT, padx=2)

    btn_edit = ttk.Button(panel, text="✏️ Изменить",
                          command=lambda: self.edit_record(table_name))
    btn_edit.pack(side=tk.LEFT, padx=2)

    btn_del = ttk.Button(panel, text="🗑️ Удалить",
                         command=lambda: self.delete_record(table_name))
    btn_del.pack(side=tk.LEFT, padx=2)

    btn_refresh = ttk.Button(panel, text="🔄 Обновить",
                             command=lambda: self.load_table_data(table_name))
    btn_refresh.pack(side=tk.LEFT, padx=2)

    # --- Сортировка ---
    ttk.Label(panel, text="Сортировать по:").pack(side=tk.LEFT, padx=(10, 2))

    # Получаем список отображаемых колонок (русские заголовки) из конфига
    if table_name in self.table_config:
        russian_headers = self.table_config[table_name][1]
    else:
        russian_headers = []

    # Комбобокс выбора колонки
    sort_var = tk.StringVar()
    sort_combo = ttk.Combobox(panel, textvariable=sort_var,
                              values=russian_headers, state="readonly", width=20)
    sort_combo.pack(side=tk.LEFT, padx=2)

    # Порядок сортировки
    order_var = tk.StringVar(value="По возрастанию")
    order_combo = ttk.Combobox(panel, textvariable=order_var,
                               values=["По возрастанию", "По убыванию"], state="readonly", width=15)
    order_combo.pack(side=tk.LEFT, padx=2)

    btn_sort = ttk.Button(panel, text="Применить",
                          command=lambda: self.sort_table(table_name, sort_var.get(), order_var.get()))
    btn_sort.pack(side=tk.LEFT, padx=2)

    # Сохраняем переменные для доступа при сортировке
    self.crud_panels[table_name] = {
        "frame": panel,
        "sort_var": sort_var,
        "order_var": order_var
    }


# ---------------------------------------------------------------------
#                      ДОБАВЛЕНИЕ ЗАПИСИ
# ---------------------------------------------------------------------
def _add_record(self, table_name):
    """Открывает диалог добавления новой записи"""
    dialog = AddEditDialog(self, table_name, record_id=None)
    self.root.wait_window(dialog.top)
    self.load_table_data(table_name)


def _edit_record(self, table_name):
    """Открывает диалог редактирования выбранной записи"""
    tree = self.treeviews.get(table_name)
    if not tree:
        return
    selection = tree.selection()
    if not selection:
        messagebox.showwarning("Нет выбора", "Выберите запись для редактирования.")
        return

    item = tree.item(selection[0])
    if not item['values']:
        return
    record_id = item['values'][0]
    dialog = AddEditDialog(self, table_name, record_id=record_id)
    self.root.wait_window(dialog.top)
    self.load_table_data(table_name)


def _delete_record(self, table_name):
    """Удаляет выбранную запись после подтверждения"""
    tree = self.treeviews.get(table_name)
    if not tree:
        return
    selection = tree.selection()
    if not selection:
        messagebox.showwarning("Нет выбора", "Выберите запись для удаления.")
        return

    table_name_ru = _get_table_name_russian(table_name)
    if not messagebox.askyesno("Подтверждение удаления", 
                               f"Вы действительно хотите удалить выбранную запись из таблицы «{table_name_ru}»?"):
        return

    item = tree.item(selection[0])
    record_id = item['values'][0]

    try:
        self.cursor.execute(f"DELETE FROM {table_name} WHERE id = ?", (record_id,))
        self.conn.commit()
        self.load_table_data(table_name)
        messagebox.showinfo("Успех", "Запись успешно удалена.")
    except sqlite3.Error as e:
        self.conn.rollback()
        messagebox.showerror("Ошибка", f"Не удалось удалить запись:\n{e}")


def _sort_table(self, table_name, column_russian, order):
    """Сортирует текущую таблицу по выбранной колонке"""
    if not column_russian:
        messagebox.showwarning("Ошибка", "Выберите колонку для сортировки.")
        return

    # Преобразуем русский порядок в SQL
    order_sql = "ASC" if order == "По возрастанию" else "DESC"

    config = self.table_config.get(table_name)
    if not config:
        return
    russian_headers = config[1]
    if column_russian not in russian_headers:
        return
    col_index = russian_headers.index(column_russian)

    base_sql = config[0]
    order_by_clause = f" ORDER BY {col_index + 1} {order_sql} LIMIT 500"

    try:
        self.cursor.execute(base_sql + order_by_clause)
        rows = self.cursor.fetchall()

        tree = self.treeviews[table_name]
        tree.delete(*tree.get_children())
        for row in rows:
            tree.insert("", tk.END, values=list(row))

        self.status_var.set(f"{self._get_display_name(table_name)}: {len(rows)} записей (сортировка: {column_russian}, {order.lower()})")
    except sqlite3.Error as e:
        messagebox.showerror("Ошибка", f"Не удалось выполнить сортировку:\n{e}")


# ---------------------------------------------------------------------
#                      ДИАЛОГ ДОБАВЛЕНИЯ/РЕДАКТИРОВАНИЯ
# ---------------------------------------------------------------------
class AddEditDialog:
    """Универсальное окно для добавления или редактирования записи"""
    def __init__(self, app, table_name, record_id=None):
        self.app = app
        self.table_name = table_name
        self.record_id = record_id
        self.mode = "edit" if record_id is not None else "add"

        table_name_ru = _get_table_name_russian(table_name)
        action = "Редактирование записи" if self.mode == "edit" else "Добавление записи"
        
        self.top = tk.Toplevel(app.root)
        self.top.title(f"{action} — {table_name_ru}")
        self.top.grab_set()
        self.top.transient(app.root)
        self.top.resizable(False, False)
        
        # Центрируем диалог после инициализации всех элементов
        self.top.after(10, lambda: center_dialog(self.top, app.root))

        # Получаем информацию о колонках таблицы
        self.columns_info = app.get_table_info(table_name)
        # Отфильтровываем колонку id (автоинкремент)
        self.columns = [col for col in self.columns_info if not (col[5] == 1 and col[1] == 'id')]

        # Получаем внешние ключи
        self.foreign_keys = app.get_foreign_keys(table_name)
        self.fk_map = {}
        for fk in self.foreign_keys:
            self.fk_map[fk[3]] = fk

        # Словарь для хранения виджетов ввода
        self.entries = {}

        # Построение формы
        self._build_form()

        # Если режим редактирования — загружаем текущие данные
        if self.mode == "edit":
            self._load_record()

        # Кнопки
        btn_frame = ttk.Frame(self.top)
        btn_frame.pack(pady=10)

        ttk.Button(btn_frame, text="💾 Сохранить", command=self._save).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="❌ Отмена", command=self.top.destroy).pack(side=tk.LEFT, padx=5)

    def _build_form(self):
        """Создаёт поля ввода на основе информации о колонках"""
        main_frame = ttk.Frame(self.top, padding="10")
        main_frame.pack()

        row = 0
        for col in self.columns:
            cid, name, type_, notnull, dflt_value, pk = col
            if name == 'id' and pk == 1:
                continue

            # Переводим название колонки на русский
            label_ru = _get_column_translation(name, self.table_name)
            label_text = f"{label_ru}:" + (" *" if notnull == 1 else "")
            ttk.Label(main_frame, text=label_text).grid(row=row, column=0, sticky=tk.W, padx=5, pady=2)

            # Если колонка является внешним ключом — создаём Combobox
            if name in self.fk_map:
                fk_info = self.fk_map[name]
                related_data = self.app.get_related_data(fk_info)
                if related_data:
                    combo = ttk.Combobox(main_frame, state="readonly", width=40)
                    combo['values'] = list(related_data.values())
                    combo.grid(row=row, column=1, padx=5, pady=2, sticky=tk.W)
                    self.entries[name] = (combo, related_data)
                else:
                    entry = ttk.Entry(main_frame, width=50)
                    entry.grid(row=row, column=1, padx=5, pady=2, sticky=tk.W)
                    self.entries[name] = entry
            else:
                # Обычное поле
                entry = ttk.Entry(main_frame, width=50)
                entry.grid(row=row, column=1, padx=5, pady=2, sticky=tk.W)

                # Для длинных текстовых полей делаем многострочное поле
                if 'TEXT' in type_.upper() or name in ['work_done', 'mentor_review', 'supervisor_review']:
                    entry.destroy()
                    text_widget = tk.Text(main_frame, width=50, height=4, wrap=tk.WORD)
                    text_widget.grid(row=row, column=1, padx=5, pady=2, sticky=tk.W)
                    self.entries[name] = text_widget
                else:
                    self.entries[name] = entry

            row += 1

        # Пояснение: * — обязательное поле
        ttk.Label(main_frame, text="* — обязательное для заполнения поле", 
                  foreground="gray").grid(row=row, column=0, columnspan=2, pady=5)

    def _load_record(self):
        """Загружает данные записи в поля формы (для редактирования)"""
        try:
            self.app.cursor.execute(f"SELECT * FROM {self.table_name} WHERE id = ?", (self.record_id,))
            record = self.app.cursor.fetchone()
            if not record:
                messagebox.showerror("Ошибка", "Запись не найдена.")
                self.top.destroy()
                return

            # Преобразуем sqlite3.Row в обычный словарь
            record_dict = {key: record[key] for key in record.keys()}

            for name, widget in self.entries.items():
                value = record_dict.get(name)
                if value is None:
                    value = ""

                if isinstance(widget, tuple):  # Combobox
                    combo, related_data = widget
                    # Приводим value к int, если это ID
                    try:
                        value_int = int(value) if value != "" else None
                    except (ValueError, TypeError):
                        value_int = None
                    
                    display_value = related_data.get(value_int, "") if value_int is not None else ""
                    combo.set(display_value)
                elif isinstance(widget, tk.Text):  # Text widget
                    widget.delete('1.0', tk.END)
                    widget.insert('1.0', str(value))
                else:  # Entry
                    widget.delete(0, tk.END)
                    widget.insert(0, str(value))
        except sqlite3.Error as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить данные записи:\n{e}")
            self.top.destroy()

    def _save(self):
        """Собирает данные из формы, проверяет и сохраняет в БД"""
        data = {}
        errors = []

        for col in self.columns:
            cid, name, type_, notnull, dflt_value, pk = col
            if name == 'id' and pk == 1:
                continue

            is_notnull = notnull == 1
            type_upper = type_.upper()

            widget = self.entries.get(name)
            if widget is None:
                continue

            # Получаем значение
            if isinstance(widget, tuple):
                combo, related_data = widget
                display_text = combo.get().strip()
                if display_text == "":
                    value = None
                else:
                    reverse_map = {v: k for k, v in related_data.items()}
                    value = reverse_map.get(display_text)
                    
                    # Добавляем диагностику
                    if value is None:
                        label_ru = _get_column_translation(name, self.table_name)
                        errors.append(f"Для поля «{label_ru}» выбрано недопустимое значение: '{display_text}'")
                        continue
            elif isinstance(widget, tk.Text):
                value = widget.get('1.0', tk.END).strip()
                if value == "":
                    value = None
            else:
                value = widget.get().strip()
                if value == "":
                    value = None

            # Проверка обязательных полей
            if is_notnull and value is None:
                label_ru = _get_column_translation(name, self.table_name)
                errors.append(f"Поле «{label_ru}» обязательно для заполнения.")
                continue

            # Проверка числовых типов
            if value is not None:
                label_ru = _get_column_translation(name, self.table_name)
                if 'INT' in type_upper:
                    try:
                        value = int(value)
                    except ValueError:
                        errors.append(f"Поле «{label_ru}» должно быть целым числом.")
                        continue
                elif 'REAL' in type_upper or 'FLOAT' in type_upper or 'DOUBLE' in type_upper:
                    try:
                        value = float(value)
                    except ValueError:
                        errors.append(f"Поле «{label_ru}» должно быть числом.")
                        continue
                elif 'DATE' in type_upper or name.endswith('_date') or 'date' in name.lower():
                    try:
                        datetime.strptime(value, '%Y-%m-%d')
                    except ValueError:
                        errors.append(f"Поле «{label_ru}» должно быть датой в формате ГГГГ-ММ-ДД.")
                        continue

            data[name] = value

        if errors:
            messagebox.showerror("Ошибки ввода", "\n".join(errors))
            return

        # Выполняем INSERT или UPDATE
        try:
            if self.mode == "add":
                columns = ', '.join(data.keys())
                placeholders = ', '.join(['?'] * len(data))
                query = f"INSERT INTO {self.table_name} ({columns}) VALUES ({placeholders})"
                self.app.cursor.execute(query, tuple(data.values()))
            else:
                set_clause = ', '.join([f"{col} = ?" for col in data.keys()])
                query = f"UPDATE {self.table_name} SET {set_clause} WHERE id = ?"
                self.app.cursor.execute(query, tuple(data.values()) + (self.record_id,))

            self.app.conn.commit()
            self.top.destroy()
            messagebox.showinfo("Успех", "Запись успешно сохранена.")

        except sqlite3.IntegrityError as e:
            self.app.conn.rollback()
            messagebox.showerror("Ошибка целостности данных", f"Нарушение ограничений базы данных:\n{e}")
        except sqlite3.Error as e:
            self.app.conn.rollback()
            messagebox.showerror("Ошибка базы данных", f"Не удалось сохранить запись:\n{e}")