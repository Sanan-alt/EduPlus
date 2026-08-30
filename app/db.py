from datetime import datetime
from pathlib import Path
import os, json, csv, secrets, string
import pandas as pd
import pyodbc
from pymongo import MongoClient
from werkzeug.security import generate_password_hash
from .config import *

ROOT=Path(__file__).resolve().parents[1]
STORAGE=ROOT/'storage'
STORAGE.mkdir(exist_ok=True)
MANIFEST=STORAGE/'SPAS_STORAGE_MANIFEST.json'

def _token(n=12): return ''.join(secrets.choice(string.ascii_letters+string.digits) for _ in range(n))
def _read_json(path, default):
    try:return json.loads(path.read_text(encoding='utf-8'))
    except Exception:return default

def _ensure_fallback():
    if not MANIFEST.exists():
        token=_token()
        manifest={'format':'SPAS_OFFLINE_STORAGE_V1','token':token,'files':{}}
        for key in ['students','faculty','subjects','departments','admins','attendance','marks','feedback']:
            name=f'SPAS_{key.upper()}_{token}.json';manifest['files'][key]=name
            (STORAGE/name).write_text('[]',encoding='utf-8')
        manifest['logs']=f'SPAS_LOGS_{token}.docx'
        MANIFEST.write_text(json.dumps(manifest,indent=2),encoding='utf-8')
        _write_docx_log('Offline storage initialized')
    return _read_json(MANIFEST,{})

def _path(key):
    m=_ensure_fallback(); return STORAGE/m['files'][key]

def _get(key): return _read_json(_path(key),[])
def _put(key,rows):
    _path(key).write_text(json.dumps(rows,indent=2,default=str),encoding='utf-8')
    if key in {'students','faculty','subjects','attendance','marks'}:
        pd.DataFrame(rows).to_csv(STORAGE/(_path(key).stem+'.csv'),index=False)

def _write_docx_log(message):
    try:
        from docx import Document
        m=_ensure_fallback(); p=STORAGE/m.get('logs','SPAS_LOGS.docx')
        if p.exists():
            doc=Document(str(p))
        else:
            doc=Document();doc.add_heading('SPAS Offline Activity Log',0)
        doc.add_paragraph(f'{datetime.now():%Y-%m-%d %H:%M:%S} — {message}')
        doc.save(str(p))
    except Exception:
        pass

def _sql():
    cs=f'DRIVER={{{SQL_DRIVER}}};SERVER={SQL_SERVER};DATABASE={SQL_DATABASE};Trusted_Connection=yes;TrustServerCertificate=yes;'
    return pyodbc.connect(cs,timeout=5)

def sql_available():
    try:
        c=_sql();c.close();return True
    except Exception:return False

def mongo_available():
    try:
        c=MongoClient(MONGO_URI,serverSelectionTimeoutMS=2500);c.admin.command('ping');c.close();return True
    except Exception:return False

def _sync_local_to_sql():
    if not sql_available(): return False
    c=_sql();cur=c.cursor()
    try:
        # Faculty
        for x in _get('faculty'):
            if not cur.execute('SELECT 1 FROM Faculty WHERE faculty_id=?',(x['faculty_id'],)).fetchone():
                cur.execute('SET IDENTITY_INSERT Faculty ON');cur.execute('INSERT INTO Faculty(faculty_id,name,department) VALUES(?,?,?)',(x['faculty_id'],x['name'],x.get('department')));cur.execute('SET IDENTITY_INSERT Faculty OFF')
        # Departments
        for x in _get('departments'):
            if not cur.execute('SELECT 1 FROM Departments WHERE department_id=?',(x['department_id'],)).fetchone():
                cur.execute('SET IDENTITY_INSERT Departments ON');cur.execute('INSERT INTO Departments(department_id,department_name) VALUES(?,?)',(x['department_id'],x['department_name']));cur.execute('SET IDENTITY_INSERT Departments OFF')
        # Demo admin accounts
        for x in _get('admins'):
            if not cur.execute('SELECT 1 FROM Users WHERE user_id=? OR username=?',(x['user_id'],x['username'])).fetchone():
                cur.execute('SET IDENTITY_INSERT Users ON');cur.execute('INSERT INTO Users(user_id,username,password_hash,role,display_name) VALUES(?,?,?,?,?)',(x['user_id'],x['username'],x['password_hash'],x['role'],x['display_name']));cur.execute('SET IDENTITY_INSERT Users OFF')
        # Students
        for x in _get('students'):
            if not cur.execute('SELECT 1 FROM Students WHERE student_id=? OR roll_number=?',(x['student_id'],x['roll_number'])).fetchone():
                cur.execute('SET IDENTITY_INSERT Students ON');cur.execute('INSERT INTO Students(student_id,name,roll_number,course,semester,faculty_id) VALUES(?,?,?,?,?,?)',(x['student_id'],x['name'],x['roll_number'],x.get('course'),x.get('semester'),x.get('faculty_id')));cur.execute('SET IDENTITY_INSERT Students OFF')
        for x in _get('subjects'):
            if not cur.execute('SELECT 1 FROM Subjects WHERE subject_id=?',(x['subject_id'],)).fetchone():
                cur.execute('SET IDENTITY_INSERT Subjects ON');cur.execute('INSERT INTO Subjects(subject_id,subject_name,faculty_id) VALUES(?,?,?)',(x['subject_id'],x['subject_name'],x.get('faculty_id')));cur.execute('SET IDENTITY_INSERT Subjects OFF')
        for x in _get('attendance'):
            if not cur.execute('SELECT 1 FROM Attendance WHERE attendance_id=?',(x['attendance_id'],)).fetchone():
                cur.execute('SET IDENTITY_INSERT Attendance ON');cur.execute('INSERT INTO Attendance(attendance_id,student_id,subject_id,att_date,status) VALUES(?,?,?,?,?)',(x['attendance_id'],x['student_id'],x['subject_id'],x['att_date'],x['status']));cur.execute('SET IDENTITY_INSERT Attendance OFF')
        for x in _get('marks'):
            if not cur.execute('SELECT 1 FROM Marks WHERE marks_id=?',(x['marks_id'],)).fetchone():
                cur.execute('SET IDENTITY_INSERT Marks ON');cur.execute('INSERT INTO Marks(marks_id,student_id,subject_id,exam_type,score) VALUES(?,?,?,?,?)',(x['marks_id'],x['student_id'],x['subject_id'],x['exam_type'],x.get('score')));cur.execute('SET IDENTITY_INSERT Marks OFF')
        c.commit();return True
    except Exception:
        c.rollback();return False
    finally:c.close()

def _sync_sql_to_local():
    try:
        for key,fn in [('faculty',faculty),('students',students),('subjects',subjects),('attendance',attendance),('marks',marks)]:
            rows=fn(use_local=False).to_dict('records');_put(key,rows)
        return True
    except Exception:return False

def _seed_local():
    if len(_get('faculty')) >= 500 and len(_get('students')) >= 500 and len(_get('subjects')) >= 500 and len(_get('departments')) >= 500 and len(_get('admins')) >= 500:
        return
    departments=[{'department_id':i,'department_name':name} for i,name in enumerate(['Computer Science','Web Engineering','Artificial Intelligence & Machine Learning','Data Science','Software Engineering']+[f'Department {i:03d}' for i in range(6,501)],1)]
    faculty_names=[('Dr. Ahmed Raza','Computer Science'),('Ms. Sara Khan','Web Engineering'),('M Ali Raza','Artificial Intelligence & Machine Learning')]+[(f'Dr. Faculty {i:03d}',departments[i+2]['department_name']) for i in range(4,501)]
    faculties=[{'faculty_id':i,'name':n,'department':d} for i,(n,d) in enumerate(faculty_names,1)]
    students=[{'student_id':i,'name':f'Demo Student {i:03d}','roll_number':f'SPAS-{i:04d}','course':['Computer Science','Software Engineering','Data Science','AIML'][i%4],'semester':1+((i-1)%4),'faculty_id':i} for i in range(1,501)]
    subject_names=[('Database Systems',1),('Web Development',2),('AIML',3),('Python & Data Analytics',4),('Computer Networks',5)]+[(f'Subject {i:03d}',((i-1)%500)+1) for i in range(6,501)]
    subjects=[{'subject_id':i,'subject_name':n,'faculty_id':fid} for i,(n,fid) in enumerate(subject_names,1)]
    admins=[{'user_id':i,'username':f'admin{i:03d}','password_hash':generate_password_hash(os.getenv('SPAS_ADMIN_DUMMY_PASSWORD','admin123')),'role':'Admin','display_name':f'Demo Admin {i:03d}'} for i in range(1,501)]
    from datetime import date,timedelta
    att=[];aid=1;marks=[];mid=1
    for sid in range(1,501):
        for d in range(5):
            status='Absent' if (sid+d)%9==0 else ('Leave' if (sid+d)%17==0 else 'Present')
            att.append({'attendance_id':aid,'student_id':sid,'subject_id':((sid-1)%5)+1,'att_date':str(date.today()-timedelta(days=5-d)),'status':status});aid+=1
        base=50+(sid%45)
        for exam,score in [('Internal',base),('Assignment',min(100,base+5)),('Final',min(100,base+2))]:
            marks.append({'marks_id':mid,'student_id':sid,'subject_id':((sid-1)%5)+1,'exam_type':exam,'score':score});mid+=1
    for k,v in [('departments',departments),('faculty',faculties),('students',students),('subjects',subjects),('admins',admins),('attendance',att),('marks',marks)]: _put(k,v)


def initialize_storage():
    _ensure_fallback()
    if os.getenv('SPAS_SEED_DEMO','0') == '1': _seed_local()
    if sql_available(): _sync_local_to_sql(); _sync_sql_to_local()
    return storage_mode()

def storage_mode(): return 'SQL Server + MongoDB' if sql_available() and mongo_available() else ('SQL Server' if sql_available() else 'Offline files')


def _df_sql(query,params=()):
    c=_sql()
    try:return pd.read_sql_query(query,c,params=list(params))
    finally:c.close()

def _id_local(key):
    rows=_get(key); field={'students':'student_id','faculty':'faculty_id','subjects':'subject_id','departments':'department_id','admins':'user_id','attendance':'attendance_id','marks':'marks_id'}[key]; return max([int(x.get(field,0)) for x in rows] or [0])+1

def departments(use_local=None):
    if use_local is None: use_local=not sql_available()
    if not use_local:
        try:return _df_sql('SELECT department_id,department_name FROM Departments ORDER BY department_id')
        except Exception:use_local=True
    return pd.DataFrame(_get('departments'),columns=['department_id','department_name'])

def admins(use_local=None):
    if use_local is None: use_local=not sql_available()
    if not use_local:
        try:return _df_sql("SELECT user_id,username,role,display_name,created_at FROM Users WHERE role='Admin' ORDER BY user_id")
        except Exception:use_local=True
    return pd.DataFrame(_get('admins'),columns=['user_id','username','password_hash','role','display_name'])

def students(use_local=None):
    if use_local is None:use_local=not sql_available()
    if not use_local:
        try:return _df_sql('SELECT student_id,name,roll_number,course,semester,faculty_id FROM Students ORDER BY student_id')
        except Exception:use_local=True
    return pd.DataFrame(_get('students'),columns=['student_id','name','roll_number','course','semester','faculty_id'])

def faculty(use_local=None):
    if use_local is None:use_local=not sql_available()
    if not use_local:
        try:return _df_sql('SELECT faculty_id,name,department FROM Faculty ORDER BY faculty_id')
        except Exception:use_local=True
    return pd.DataFrame(_get('faculty'),columns=['faculty_id','name','department'])

def subjects(use_local=None):
    if use_local is None:use_local=not sql_available()
    if not use_local:
        try:return _df_sql('SELECT s.subject_id,s.subject_name,s.faculty_id,f.name faculty_name FROM Subjects s LEFT JOIN Faculty f ON f.faculty_id=s.faculty_id ORDER BY s.subject_id')
        except Exception:use_local=True
    f=faculty(True);s=pd.DataFrame(_get('subjects'))
    if s.empty:s=pd.DataFrame(columns=['subject_id','subject_name','faculty_id'])
    s['faculty_name']=s.faculty_id.map(dict(zip(f.faculty_id,f.name))) if not f.empty else None
    return s

def attendance(use_local=None):
    if use_local is None:use_local=not sql_available()
    if not use_local:
        try:return _df_sql('SELECT a.attendance_id,a.student_id,st.name student_name,st.roll_number,a.subject_id,su.subject_name,a.att_date,a.status,st.faculty_id FROM Attendance a JOIN Students st ON st.student_id=a.student_id JOIN Subjects su ON su.subject_id=a.subject_id ORDER BY a.att_date DESC,a.attendance_id DESC')
        except Exception:use_local=True
    a=pd.DataFrame(_get('attendance'));s=students(True);su=subjects(True)
    if a.empty:return pd.DataFrame(columns=['attendance_id','student_id','student_name','roll_number','subject_id','subject_name','att_date','status','faculty_id'])
    a=a.merge(s[['student_id','name','roll_number','faculty_id']],on='student_id',how='left').merge(su[['subject_id','subject_name']],on='subject_id',how='left').rename(columns={'name':'student_name'})
    return a.sort_values(['att_date','attendance_id'],ascending=False)

def marks(use_local=None):
    if use_local is None:use_local=not sql_available()
    if not use_local:
        try:return _df_sql('SELECT m.marks_id,m.student_id,st.name student_name,st.roll_number,m.subject_id,su.subject_name,m.exam_type,m.score,st.faculty_id FROM Marks m JOIN Students st ON st.student_id=m.student_id JOIN Subjects su ON su.subject_id=m.subject_id ORDER BY m.marks_id DESC')
        except Exception:use_local=True
    m=pd.DataFrame(_get('marks'));s=students(True);su=subjects(True)
    if m.empty:return pd.DataFrame(columns=['marks_id','student_id','student_name','roll_number','subject_id','subject_name','exam_type','score','faculty_id'])
    return m.merge(s[['student_id','name','roll_number','faculty_id']],on='student_id',how='left').merge(su[['subject_id','subject_name']],on='subject_id',how='left').rename(columns={'name':'student_name'})

def add_student(name,roll,course,semester,faculty_id):
    if not faculty_id:raise ValueError('A faculty must be selected.')
    if len(students()[students().faculty_id==int(faculty_id)])>=25:raise ValueError('This faculty already has the maximum 25 students.')
    if sql_available():
        try:
            c=_sql();cur=c.cursor();cur.execute('INSERT INTO Students(name,roll_number,course,semester,faculty_id) OUTPUT INSERTED.student_id VALUES(?,?,?,?,?)',(name,roll,course,int(semester),int(faculty_id)));rid=cur.fetchone()[0];c.commit();c.close();_sync_sql_to_local();return int(rid)
        except Exception: pass
    rows=_get('students');rid=_id_local('students');rows.append({'student_id':rid,'name':name,'roll_number':roll,'course':course,'semester':int(semester),'faculty_id':int(faculty_id)});_put('students',rows);_write_docx_log(f'Added student {roll}');return rid

def delete_student(i):
    if sql_available():
        try:
            c=_sql();cur=c.cursor()
            for t in ['Attendance','Marks']:cur.execute(f'DELETE FROM {t} WHERE student_id=?',(i,))
            cur.execute('DELETE FROM Students WHERE student_id=?',(i,));c.commit();c.close();_sync_sql_to_local();return
        except Exception:pass
    for key,field in [('students','student_id'),('attendance','student_id'),('marks','student_id')]:_put(key,[x for x in _get(key) if int(x.get(field,-1))!=int(i)])

def add_faculty(name,dept):
    if sql_available():
        try:
            c=_sql();cur=c.cursor();cur.execute('INSERT INTO Faculty(name,department) OUTPUT INSERTED.faculty_id VALUES(?,?)',(name,dept));rid=cur.fetchone()[0];c.commit();c.close();_sync_sql_to_local();return int(rid)
        except Exception:pass
    rows=_get('faculty');rid=_id_local('faculty');rows.append({'faculty_id':rid,'name':name,'department':dept});_put('faculty',rows);return rid

def add_subject(name,faculty_id):
    if sql_available():
        try:
            c=_sql();cur=c.cursor();cur.execute('INSERT INTO Subjects(subject_name,faculty_id) OUTPUT INSERTED.subject_id VALUES(?,?)',(name,faculty_id or None));rid=cur.fetchone()[0];c.commit();c.close();_sync_sql_to_local();return int(rid)
        except Exception:pass
    rows=_get('subjects');rid=_id_local('subjects');rows.append({'subject_id':rid,'subject_name':name,'faculty_id':int(faculty_id) if faculty_id else None});_put('subjects',rows);return rid

def add_attendance(student,subject,date,status):
    if status not in ('Present','Absent','Leave'):raise ValueError('Status must be Present, Absent or Leave.')
    if sql_available():
        try:
            c=_sql();cur=c.cursor();cur.execute('INSERT INTO Attendance(student_id,subject_id,att_date,status) OUTPUT INSERTED.attendance_id VALUES(?,?,?,?,?)',(student,subject,date,status));rid=cur.fetchone()[0];c.commit();c.close();_sync_sql_to_local();return int(rid)
        except Exception:pass
    rows=_get('attendance');rid=_id_local('attendance');rows.append({'attendance_id':rid,'student_id':int(student),'subject_id':int(subject),'att_date':str(date),'status':status});_put('attendance',rows);_write_docx_log(f'Attendance: student={student}, status={status}');return rid

def delete_attendance(i):
    if sql_available():
        try:c=_sql();c.execute('DELETE FROM Attendance WHERE attendance_id=?',(i,));c.commit();c.close();_sync_sql_to_local();return
        except Exception:pass
    _put('attendance',[x for x in _get('attendance') if int(x.get('attendance_id',-1))!=int(i)])

def add_marks(student,subject,exam,score):
    if exam not in ('Internal','Assignment','Final'):raise ValueError('Invalid exam type')
    score=None if score in (None,'') else float(score)
    if score is not None and not 0<=score<=100:raise ValueError('Score must be 0-100')
    if sql_available():
        try:c=_sql();cur=c.cursor();cur.execute('INSERT INTO Marks(student_id,subject_id,exam_type,score) OUTPUT INSERTED.marks_id VALUES(?,?,?,?)',(student,subject,exam,score));rid=cur.fetchone()[0];c.commit();c.close();_sync_sql_to_local();return int(rid)
        except Exception:pass
    rows=_get('marks');rid=_id_local('marks');rows.append({'marks_id':rid,'student_id':int(student),'subject_id':int(subject),'exam_type':exam,'score':score});_put('marks',rows);return rid

def delete_marks(i):
    if sql_available():
        try:c=_sql();c.execute('DELETE FROM Marks WHERE marks_id=?',(i,));c.commit();c.close();_sync_sql_to_local();return
        except Exception:pass
    _put('marks',[x for x in _get('marks') if int(x.get('marks_id',-1))!=int(i)])

def search_students(q):
    q=q.strip().lower();s=students();return s[s.apply(lambda r:q in str(r['name']).lower() or q in str(r['roll_number']).lower() or q in str(r['course']).lower(),axis=1)]

def feedback_insert(roll,subject,message):
    if mongo_available():
        try:
            with MongoClient(MONGO_URI,serverSelectionTimeoutMS=3000) as c:c[MONGO_DATABASE].Feedback.insert_one({'student_roll':roll,'subject':subject,'message':message,'date':datetime.now()})
            return
        except Exception:pass
    rows=_get('feedback');rows.append({'student_roll':roll,'subject':subject,'message':message,'date':datetime.now().isoformat()});_put('feedback',rows);_write_docx_log(f'Feedback submitted by {roll}: {subject}')

def feedback_all(limit=100):
    if mongo_available():
        try:
            with MongoClient(MONGO_URI,serverSelectionTimeoutMS=3000) as c:return list(c[MONGO_DATABASE].Feedback.find({},{'_id':0}).sort('date',-1).limit(limit))
        except Exception:pass
    return list(reversed(_get('feedback')[-limit:]))

def log(action,role,roll=None,faculty_name=None):
    payload={'action':action,'user_role':role,'roll_number':roll,'faculty_name':faculty_name,'timestamp':datetime.now().isoformat()}
    if mongo_available():
        try:
            with MongoClient(MONGO_URI,serverSelectionTimeoutMS=3000) as c:c[MONGO_DATABASE].Logs.insert_one(payload);return
        except Exception:pass
    _write_docx_log(f'{action} | role={role} | roll={roll} | faculty={faculty_name}')

def migrate_local_to_databases():
    if sql_available():_sync_local_to_sql();_sync_sql_to_local()
    # Feedback/logs remain in local docx/json until Mongo is available; import feedback when possible.
    if mongo_available():
        try:
            with MongoClient(MONGO_URI,serverSelectionTimeoutMS=3000) as c:
                col=c[MONGO_DATABASE].Feedback
                existing={(x.get('student_roll'),x.get('subject'),x.get('message')) for x in col.find({}, {'student_roll':1,'subject':1,'message':1})}
                for x in _get('feedback'):
                    k=(x.get('student_roll'),x.get('subject'),x.get('message'))
                    if k not in existing:col.insert_one(x)
        except Exception:pass
