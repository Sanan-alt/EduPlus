import os
import pyodbc

SQL_SERVER=os.getenv('SPAS_SQL_SERVER',r'localhost\SQLEXPRESS')
SQL_DATABASE=os.getenv('SPAS_SQL_DATABASE','Student_Performance_DB')

def _detect_driver():
    requested=os.getenv('SPAS_SQL_DRIVER')
    if requested:
        return requested
    drivers=[d for d in pyodbc.drivers() if 'SQL Server' in d]
    # Prefer the newest installed Microsoft ODBC driver; fall back to 17.
    for name in ('ODBC Driver 18 for SQL Server','ODBC Driver 17 for SQL Server'):
        if name in drivers:
            return name
    if drivers:
        return drivers[-1]
    return 'ODBC Driver 17 for SQL Server'

SQL_DRIVER=_detect_driver()
MONGO_URI=os.getenv('SPAS_MONGO_URI','mongodb://localhost:27017/')
MONGO_DATABASE=os.getenv('SPAS_MONGO_DATABASE','Student_Performance_DB')
ADMIN_USERNAME=os.getenv('SPAS_ADMIN_USERNAME','admin')
ADMIN_PASSWORD=os.getenv('SPAS_ADMIN_PASSWORD','admin123')
FACULTY_PASSWORD=os.getenv('SPAS_FACULTY_PASSWORD','faculty123')
STUDENT_PASSWORD=os.getenv('SPAS_STUDENT_PASSWORD','student123')
