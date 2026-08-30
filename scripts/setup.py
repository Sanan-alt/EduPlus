import os, re, sys
from pathlib import Path
import pyodbc
from pymongo import MongoClient
ROOT=Path(__file__).resolve().parents[1]
server=os.getenv('SPAS_SQL_SERVER',r'localhost\SQLEXPRESS'); db='Student_Performance_DB'
drivers=[d for d in pyodbc.drivers() if 'SQL Server' in d]
driver=os.getenv('SPAS_SQL_DRIVER') or next((d for d in ('ODBC Driver 18 for SQL Server','ODBC Driver 17 for SQL Server') if d in drivers),drivers[-1] if drivers else 'ODBC Driver 17 for SQL Server')
cs=f'DRIVER={{{driver}}};SERVER={server};DATABASE=master;Trusted_Connection=yes;TrustServerCertificate=yes;'
print('Connecting to SQL Server:',server)
con=pyodbc.connect(cs,timeout=8);con.autocommit=True;cur=con.cursor();cur.execute(f"IF DB_ID(N'{db}') IS NULL CREATE DATABASE [{db}]");con.close()
cs=f'DRIVER={{{driver}}};SERVER={server};DATABASE={db};Trusted_Connection=yes;TrustServerCertificate=yes;';con=pyodbc.connect(cs,timeout=8);cur=con.cursor()
# Execute individual statements; schema is deliberately simple.
for stmt in [x.strip() for x in (ROOT/'schema.sql').read_text(encoding='utf-8').replace('GO','').split(';') if x.strip() and not x.lstrip().startswith('--')]:
    try:cur.execute(stmt)
    except Exception as e:print('Schema note:',e)
# Upgrade existing installations without destroying data.
for stmt in [
"IF COL_LENGTH('Students','faculty_id') IS NULL ALTER TABLE Students ADD faculty_id INT NULL",
"IF NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE name='FK_Students_Faculty') ALTER TABLE Students ADD CONSTRAINT FK_Students_Faculty FOREIGN KEY(faculty_id) REFERENCES Faculty(faculty_id)",
"IF COL_LENGTH('Attendance','status') IS NOT NULL ALTER TABLE Attendance DROP CONSTRAINT IF EXISTS CK__Attendance__statu__00000000" ]:
    try:cur.execute(stmt)
    except Exception:pass
# Best-effort constraint upgrade for existing databases.
try:
    cur.execute("DECLARE @n sysname; SELECT @n=name FROM sys.check_constraints WHERE parent_object_id=OBJECT_ID('Attendance') AND definition LIKE '%Present%Absent%'; IF @n IS NOT NULL EXEC('ALTER TABLE Attendance DROP CONSTRAINT '+QUOTENAME(@n)); ALTER TABLE Attendance ADD CONSTRAINT CK_Attendance_Status CHECK(status IN ('Present','Absent','Leave'))")
except Exception:pass
cur.execute('SELECT COUNT(*) FROM Faculty');
if cur.fetchone()[0]==0:cur.execute("INSERT INTO Faculty(name,department) VALUES ('Dr. Ahmed Raza','Computer Science'),('Ms. Sara Khan','Data Science')")
cur.execute('SELECT COUNT(*) FROM Subjects')
if cur.fetchone()[0]==0:cur.execute("INSERT INTO Subjects(subject_name,faculty_id) SELECT 'Python & Data Analytics',MIN(faculty_id) FROM Faculty UNION ALL SELECT 'Database Systems',MAX(faculty_id) FROM Faculty")
cur.execute('SELECT faculty_id FROM Faculty ORDER BY faculty_id'); fs=[x[0] for x in cur.fetchall()]
if fs:
    cur.execute('SELECT student_id FROM Students WHERE faculty_id IS NULL ORDER BY student_id'); unassigned=[x[0] for x in cur.fetchall()]
    for idx,sid in enumerate(unassigned):
        cur.execute('UPDATE Students SET faculty_id=? WHERE student_id=?',(fs[idx%len(fs)],sid))

cur.execute('SELECT COUNT(*) FROM Students')
if cur.fetchone()[0]==0:
    cur.execute('SELECT faculty_id FROM Faculty ORDER BY faculty_id');fs=[x[0] for x in cur.fetchall()]
    for i in range(1,11):cur.execute('INSERT INTO Students(name,roll_number,course,semester,faculty_id) VALUES (?,?,?,?,?)',(f'Student {i:02d}',f'CS-{100+i}','Computer Science',1+(i%4),fs[(i-1)%len(fs)]))
cur.execute('SELECT COUNT(*) FROM Attendance')
if cur.fetchone()[0]==0:
    from datetime import date,timedelta
    cur.execute('SELECT student_id FROM Students');ids=[x[0] for x in cur.fetchall()];cur.execute('SELECT subject_id FROM Subjects');subs=[x[0] for x in cur.fetchall()]
    for si,sid in enumerate(ids):
        for d in range(10):
            for sj,sub in enumerate(subs):cur.execute('INSERT INTO Attendance(student_id,subject_id,att_date,status) VALUES (?,?,?,?,?)',(sid,sub,date.today()-timedelta(days=10-d),'Absent' if (si+d+sj)%7==0 else ('Leave' if (si+d+sj)%13==0 else 'Present')))
cur.execute('SELECT COUNT(*) FROM Marks')
if cur.fetchone()[0]==0:
    cur.execute('SELECT student_id FROM Students');ids=[x[0] for x in cur.fetchall()];cur.execute('SELECT subject_id FROM Subjects');subs=[x[0] for x in cur.fetchall()]
    for si,sid in enumerate(ids):
        for sub in subs:
            for exam,base in [('Internal',45+si*4),('Assignment',55+si*3),('Final',48+si*4)]:cur.execute('INSERT INTO Marks(student_id,subject_id,exam_type,score) VALUES(?,?,?,?,?)',(sid,sub,exam,max(0,min(100,base))))
con.commit();con.close()
# Mongo is optional at this point; the launcher already decides whether it is available.
try:
    client=MongoClient(os.getenv('SPAS_MONGO_URI','mongodb://localhost:27017/'),serverSelectionTimeoutMS=3000);client.admin.command('ping');mdb=client[os.getenv('SPAS_MONGO_DATABASE',db)]
    for c in ['Feedback','Logs']:
        if c not in mdb.list_collection_names():mdb.create_collection(c)
    client.close();print('MongoDB collections ready.')
except Exception as e:print('MongoDB unavailable; offline file storage will be used:',e)
print('SQL Server setup complete.')

if os.getenv('SPAS_SEED_DEMO','0') == '1':
    try:
        sys.path.insert(0,str(ROOT)); from app import db as app_db; app_db.initialize_storage(); app_db._sync_local_to_sql()
        print('Demo dataset ready: 500 faculties, 500 students, 500 admins, 500 subjects, 500 departments.')
    except Exception as e: print('Demo seed note:',e)
else:
    print('Demo dataset installation skipped by user.')
