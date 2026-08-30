# Student Performance Analytics System (SPAS) — Flask Final

This final build converts the original Streamlit presentation layer to **Flask** while keeping the project requirements from the supplied eProject guide: Python, SQL Server/T-SQL, MongoDB, Pandas/NumPy, Scikit-learn, Matplotlib/Seaborn, role-based dashboards, imports, analytics, ML, alerts/risk classification, admin management and feedback/support.

## What is included
- Flask web application with Student, Faculty and Admin roles
- SQL Server database: Students, Faculty, Subjects, Attendance, Marks
- MongoDB collections: Feedback and Logs
- Attendance percentage and marks/assignment analytics
- Explainable risk labeling + Random Forest model using attendance, marks and assignment submission rate
- Dashboard charts and ML confusion matrix when evaluation is possible
- Student search and CRUD foundation
- Attendance and marks entry/delete
- Faculty and subject administration
- CSV/Excel bulk import
- CSV analytics export
- Feedback/support storage in MongoDB
- Login/logout and role-based route protection
- One-click `RUN_SPAS.bat` that creates a venv, installs Python packages, prepares databases/seed data, launches Flask and opens the browser

## Requirements outside Python
Install and have running:
1. Python 3.10+ (3.11/3.12 recommended)
2. Microsoft SQL Server Express with Windows Authentication; default server is `localhost\SQLEXPRESS`
3. Microsoft ODBC Driver 17 for SQL Server (or set `SPAS_SQL_DRIVER` to your installed driver)
4. MongoDB Community Server running on `mongodb://localhost:27017/`

The batch file installs the Python requirements automatically. It does not silently install database servers/drivers because those are Windows services/system components and their installers require separate administrator choices.

## Run
Double-click `RUN_SPAS.bat`.

The launcher will:
- create `.venv`
- install/update `requirements.txt`
- create `Student_Performance_DB`
- create the five required SQL tables
- create MongoDB `Feedback` and `Logs` collections
- seed demo data only if the tables are empty
- start Flask at `http://127.0.0.1:5000`

## Demo credentials
- Student: any existing roll number + `student123`
- Faculty: exact faculty name + `faculty123`
- Admin: `admin` + `admin123`

These are academic-prototype credentials. For production, replace them with a Users table and per-user password hashes.

## Import formats
Students CSV/XLSX: `name, roll_number, course, semester`
Attendance CSV/XLSX: `student_id, subject_id, att_date, status`
Marks CSV/XLSX: `student_id, subject_id, exam_type, score`

## Database configuration
Optional environment variables:
- `SPAS_SQL_SERVER`
- `SPAS_SQL_DATABASE`
- `SPAS_SQL_DRIVER`
- `SPAS_MONGO_URI`
- `SPAS_MONGO_DATABASE`
- `SPAS_ADMIN_USERNAME`, `SPAS_ADMIN_PASSWORD`
- `SPAS_FACULTY_PASSWORD`, `SPAS_STUDENT_PASSWORD`

## Project structure
```
SPAS_FLASK_FINAL/
├── app/                  # Flask routes, DB access, analytics, ML and charts
├── templates/            # Jinja HTML pages
├── static/               # CSS
├── data/                 # test-data generator / data files
├── scripts/setup.py      # DB creation + seed setup
├── schema.sql            # required SQL schema
├── requirements.txt
├── run.py
└── RUN_SPAS.bat
```

## Viva note on the ML model
The supplied design does not include a historical pass/fail target column. Therefore the application creates an explicit, explainable risk label from attendance, average marks and assignment submission rate, then trains a Random Forest classifier to reproduce those labels. The UI does not pretend this is a historical clinical/academic outcome prediction; it is a project demonstration of the requested ML workflow. With real historical outcomes, replace the derived label with the real target and retrain.
\n\n## Automatic prerequisite check / installer\n\nRun `RUN_SPAS.bat` as the normal entry point. The launcher requests Windows Administrator permission because SQL Server and MongoDB are machine-level prerequisites. Before starting Flask it checks for the required SQL Server Express `SQLEXPRESS` instance and MongoDB service. If both are present, it starts them when necessary and continues without reinstalling anything. If one or both are missing, a Windows Yes/No dialog asks whether to install them. Choosing **No** stops SPAS immediately. Choosing **Yes** uses Windows Package Manager (winget) to install the missing Microsoft SQL Server 2022 Express and MongoDB Community Server packages, then verifies the services before continuing. If an installation attempt fails, the launcher attempts to uninstall only prerequisite packages that it installed during that same attempt. Temporary package-manager/cache files are not treated as SPAS application files.\n\nThe launcher does not silently replace an existing database installation. It also auto-detects an installed Microsoft SQL Server ODBC driver (preferring Driver 18, then Driver 17), which helps the project run on more Windows PCs.\n
## New reliability and offline-storage features

- Attendance status supports **Present, Absent, and Leave**.
- Admin assigns every student to a faculty during enrollment.
- A faculty member can have **maximum 25 students**; the application blocks student 26+ for that faculty.
- Faculty users only see their assigned students, subjects, attendance, marks, analytics and exports.
- Admin users can see institution-wide data and manage faculty/subjects.
- If SQL Server and/or MongoDB are unavailable and the user declines installation, SPAS automatically runs in **Offline File Storage Mode** instead of losing data.
- Offline storage creates a unique recognizable manifest plus unique alphanumeric filenames for JSON/CSV records and a DOCX activity log under `storage/`.
- When SQL Server/MongoDB become available and SPAS is restarted, the application checks for the SPAS offline-storage manifest, loads the saved data, and migrates it into the databases without requiring the user to manually re-enter records.
- MongoDB-backed feedback/log data falls back to local files if MongoDB is unavailable.
- Recommended operational ideas researched from modern learning-analytics systems and added where appropriate: early-warning risk views, intervention/action visibility, attendance trends, class/faculty scoped dashboards, exportable reports, and clear role-based access. These patterns are consistent with current systems that emphasize early intervention, educator-scoped risk lists, attendance/assessment trends and follow-up records. 


## Optional 500-record demo dataset
RUN_SPAS.bat asks before installing demo data. If Yes: 500 faculties, 500 students, 500 admin accounts, 500 subjects and 500 departments are seeded. Required mappings: Database Systems — Dr. Ahmed Raza; Web Development — Ms. Sara Khan; AIML — M Ali Raza. Demo admin accounts: admin001–admin500, password admin123. Each demo student is assigned to one faculty and the application enforces a maximum of 25 students per faculty.
