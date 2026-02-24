Учёт практики студентов

Приложение для автоматизации учёта практики студентов. Позволяет хранить информацию о студентах, кафедрах, организациях, видах практики, руководителях, наставниках, назначениях на практику, дневниках и отзывах. Реализован удобный интерфейс с вкладками, возможностью добавления, редактирования и удаления записей, а также сортировки данных.

Функциональные возможности

- Просмотр данных в виде таблиц на отдельных вкладках для каждой сущности.
- Добавление новых записей через форму с автоматическим определением типов полей и выпадающих списков для внешних ключей.
- Редактирование существующих записей.
- Удаление записей с подтверждением.
- Сортировка данных по любому столбцу (по возрастанию/убыванию).
- Автоматическое обновление данных при переключении вкладок.
- Автоподбор ширины колонок в зависимости от содержимого.
- Русскоязычный интерфейс (названия таблиц и полей переведены).

Требования

- Python 3.6 или выше
- Стандартные библиотеки: `tkinter`, `sqlite3`, `datetime` (входят в стандартную поставку Python)

Установка и запуск

1. Скачайте файлы `Practice.py` и `crud_extension.py` в одну папку.
2. Убедитесь, что в этой же папке существует файл базы данных `practice.db` с необходимой структурой (см. раздел Структура базы данных). Если базы нет, создайте её, выполнив приведённый ниже SQL-скрипт (например, через `sqlite3` или любой другой клиент).
3. Запустите приложение:
   python Practice.py
   При запуске автоматически подключается модуль `crud_extension.py`, добавляющий функциональность CRUD.

Использование

- После запуска открывается главное окно с набором вкладок, соответствующих основным сущностям.
- При переключении на вкладку данные загружаются автоматически.
- На каждой вкладке под таблицей расположена панель управления:
  - Добавить – открывает форму для создания новой записи.
  - Изменить – открывает форму для редактирования выбранной записи (предварительно выделите строку в таблице).
  - Удалить – удаляет выбранную запись после подтверждения.
  - Обновить – перезагружает данные таблицы.
  - Сортировка: выберите столбец из выпадающего списка, укажите порядок ("По возрастанию" или "По убыванию") и нажмите Применить. Таблица будет отсортирована по указанному столбцу.

Форма добавления/редактирования

- Поля, обязательные для заполнения, помечены звёздочкой (*).
- Для полей, являющихся внешними ключами, отображается выпадающий список со связанными данными (например, список студентов для поля `student_id`).
- Поддерживаются различные типы данных: текст, целые числа, числа с плавающей точкой, даты (в формате ГГГГ-ММ-ДД). При вводе неверного формата программа выдаст предупреждение.
- Длинные текстовые поля (например, `work_done`, `mentor_review`) отображаются как многострочные текстовые области.

Структура базы данных

Приложение работает с SQLite базой данных `practice.db`. Ниже приведена схема таблиц, необходимых для работы. Вы можете создать базу, выполнив следующий SQL-скрипт:

CREATE TABLE Departments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    faculty TEXT
);

CREATE TABLE Organizations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    inn TEXT,
    kpp TEXT,
    address TEXT,
    contact_person TEXT
);

CREATE TABLE PracticeTypes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    semester INTEGER,
    duration_weeks INTEGER
);

CREATE TABLE Students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT,
    phone TEXT,
    course INTEGER,
    group_name TEXT,
    department_id INTEGER,
    FOREIGN KEY (department_id) REFERENCES Departments(id) ON DELETE SET NULL
);

CREATE TABLE Supervisors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    position TEXT,
    email TEXT,
    phone TEXT,
    department_id INTEGER,
    FOREIGN KEY (department_id) REFERENCES Departments(id) ON DELETE SET NULL
);

CREATE TABLE Mentors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    position TEXT,
    email TEXT,
    phone TEXT,
    organization_id INTEGER,
    FOREIGN KEY (organization_id) REFERENCES Organizations(id) ON DELETE SET NULL
);

CREATE TABLE Internships (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    practice_type_id INTEGER,
    organization_id INTEGER,
    mentor_id INTEGER,
    supervisor_id INTEGER,
    start_date DATE,
    end_date DATE,
    order_number TEXT,
    FOREIGN KEY (student_id) REFERENCES Students(id) ON DELETE CASCADE,
    FOREIGN KEY (practice_type_id) REFERENCES PracticeTypes(id) ON DELETE SET NULL,
    FOREIGN KEY (organization_id) REFERENCES Organizations(id) ON DELETE SET NULL,
    FOREIGN KEY (mentor_id) REFERENCES Mentors(id) ON DELETE SET NULL,
    FOREIGN KEY (supervisor_id) REFERENCES Supervisors(id) ON DELETE SET NULL
);

CREATE TABLE DailyReports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    internship_id INTEGER NOT NULL,
    date DATE NOT NULL,
    work_done TEXT,
    hours_spent REAL,
    FOREIGN KEY (internship_id) REFERENCES Internships(id) ON DELETE CASCADE
);

CREATE TABLE Reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    internship_id INTEGER NOT NULL,
    mentor_review TEXT,
    mentor_grade INTEGER,
    supervisor_review TEXT,
    final_grade INTEGER,
    FOREIGN KEY (internship_id) REFERENCES Internships(id) ON DELETE CASCADE
);

Модуль crud_extension.py

Модуль динамически расширяет основной класс `PracticeApp`, добавляя:

- Методы для создания панели CRUD на каждой вкладке.
- Получение информации о таблицах (`PRAGMA table_info`) и внешних ключах (`PRAGMA foreign_key_list`).
- Кэширование связанных данных для выпадающих списков.
- Универсальный диалог добавления/редактирования записи.
- Сортировку данных.