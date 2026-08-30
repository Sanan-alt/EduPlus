from flask import Blueprint,render_template,request,redirect,url_for,session,flash,Response
from werkzeug.utils import secure_filename
from datetime import date
import io,pandas as pd
from . import db,analytics
from .auth import login
from .ml import train,predict
from .charts import make,confusion
bp=Blueprint('main',__name__)

def user():return session.get('user')
def guard(*roles):
    u=user();return u and (not roles or u['role'] in roles)
def scoped_students():
    s=db.students();u=user()
    if u and u['role']=='Faculty':s=s[s.faculty_id==u['faculty_id']]
    if u and u['role']=='Student':s=s[s.student_id==u['student_id']]
    return s
def load():
    s=scoped_students();ids=set(s.student_id.astype(int))
    a=db.attendance();a=a[a.student_id.isin(ids)]
    m=db.marks();m=m[m.student_id.isin(ids)]
    return s,a,m,analytics.build(s,a,m)

@bp.before_app_request
def startup():
    if not getattr(startup,'done',False):
        try:db.initialize_storage();db.migrate_local_to_databases()
        except Exception:pass
        startup.done=True

@bp.route('/')
def home():return render_template('home.html',user=user(),storage=db.storage_mode())
@bp.route('/login',methods=['GET','POST'])
def login_page():
    if request.method=='POST':
        role=request.form['role'];u=login(role,request.form['identifier'],request.form['password'])
        if u:
            session['user']=u
            try:db.log('login',u['role'],u.get('roll_number'),u.get('display_name') if u['role']=='Faculty' else None)
            except Exception:pass
            return redirect(url_for('main.dashboard'))
        flash('Invalid credentials. Check the identifier and password.','danger')
    return render_template('login.html')
@bp.route('/logout')
def logout():session.clear();return redirect(url_for('main.home'))
@bp.route('/dashboard')
def dashboard():
    if not guard():return redirect(url_for('main.login_page'))
    try:
        s,a,m,r=load();charts=make(r);model,acc,cm=train(r) if len(r)>=6 else (None,None,None);pred=predict(model,r) if model else r
    except Exception as e:return render_template('error.html',message=str(e))
    return render_template('dashboard.html',r=pred,all_students=len(s),avg_att=float(r.attendance_pct.mean()) if len(r) else 0,avg_marks=float(r.average_marks.mean()) if len(r) else 0,at_risk=int((r.risk=='At Risk').sum()),charts=charts,accuracy=acc,cm=confusion(cm) if cm is not None else None)

@bp.route('/students',methods=['GET','POST'])
def students_page():
    if not guard('Admin','Faculty'):return redirect(url_for('main.dashboard'))
    if request.method=='POST':
        if user()['role']!='Admin':flash('Only Admin can enroll students and assign faculty.','danger');return redirect(request.url)
        try:
            fid=int(request.form['faculty_id']);count=len(db.students()[db.students().faculty_id==fid])
            if count>=25:raise ValueError('This faculty already has 25 students. No additional student can be assigned.')
            db.add_student(request.form['name'],request.form['roll'],request.form['course'],request.form['semester'],fid);flash('Student added and assigned to faculty.','success')
        except Exception as e:flash(str(e),'danger')
        return redirect(url_for('main.students_page'))
    q=request.args.get('q','');s=db.search_students(q) if q else db.students();
    if user()['role']=='Faculty':s=s[s.faculty_id==user()['faculty_id']]
    return render_template('students.html',rows=s.to_dict('records'),faculty=db.faculty().to_dict('records'))
@bp.route('/students/delete/<int:i>',methods=['POST'])
def student_delete(i):
    if not guard('Admin'):return redirect(url_for('main.dashboard'))
    try:db.delete_student(i);flash('Student deleted.','success')
    except Exception as e:flash(str(e),'danger')
    return redirect(url_for('main.students_page'))

@bp.route('/attendance',methods=['GET','POST'])
def attendance_page():
    if not guard('Admin','Faculty'):return redirect(url_for('main.dashboard'))
    allowed=scoped_students()
    if request.method=='POST':
        try:
            sid=int(request.form['student_id'])
            if sid not in set(allowed.student_id.astype(int)):raise ValueError('You cannot modify attendance for this student.')
            db.add_attendance(sid,request.form['subject_id'],request.form['att_date'],request.form['status']);flash('Attendance saved.','success')
        except Exception as e:flash(str(e),'danger')
    rows=db.attendance();rows=rows[rows.student_id.isin(set(allowed.student_id.astype(int)))].head(200)
    subs=db.subjects()
    if user()['role']=='Faculty':subs=subs[subs.faculty_id==user()['faculty_id']]
    return render_template('attendance.html',rows=rows.to_dict('records'),students=allowed.to_dict('records'),subjects=subs.to_dict('records'),today=date.today().isoformat())
@bp.route('/attendance/delete/<int:i>',methods=['POST'])
def attendance_delete(i):
    if not guard('Admin','Faculty'):return redirect(url_for('main.dashboard'))
    if user()['role']=='Faculty':
        row=db.attendance();x=row[row.attendance_id==i]
        if x.empty or int(x.iloc[0].faculty_id)!=int(user()['faculty_id']):return redirect(url_for('main.attendance_page'))
    db.delete_attendance(i);flash('Attendance deleted.','success');return redirect(url_for('main.attendance_page'))

@bp.route('/marks',methods=['GET','POST'])
def marks_page():
    if not guard('Admin','Faculty'):return redirect(url_for('main.dashboard'))
    allowed=scoped_students()
    if request.method=='POST':
        try:
            sid=int(request.form['student_id'])
            if sid not in set(allowed.student_id.astype(int)):raise ValueError('You cannot modify marks for this student.')
            db.add_marks(sid,request.form['subject_id'],request.form['exam_type'],request.form.get('score'));flash('Marks saved.','success')
        except Exception as e:flash(str(e),'danger')
    rows=db.marks();rows=rows[rows.student_id.isin(set(allowed.student_id.astype(int)))].head(200)
    subs=db.subjects();
    if user()['role']=='Faculty':subs=subs[subs.faculty_id==user()['faculty_id']]
    return render_template('marks.html',rows=rows.to_dict('records'),students=allowed.to_dict('records'),subjects=subs.to_dict('records'))
@bp.route('/marks/delete/<int:i>',methods=['POST'])
def marks_delete(i):
    if not guard('Admin','Faculty'):return redirect(url_for('main.dashboard'))
    if user()['role']=='Faculty':
        row=db.marks();x=row[row.marks_id==i]
        if x.empty or int(x.iloc[0].faculty_id)!=int(user()['faculty_id']):return redirect(url_for('main.marks_page'))
    db.delete_marks(i);flash('Marks deleted.','success');return redirect(url_for('main.marks_page'))

@bp.route('/manage',methods=['GET','POST'])
def manage():
    if not guard('Admin'):return redirect(url_for('main.dashboard'))
    if request.method=='POST':
        t=request.form['type']
        try:
            if t=='faculty':db.add_faculty(request.form['name'],request.form['department'])
            elif t=='subject':db.add_subject(request.form['name'],request.form.get('faculty_id'))
            flash('Record added.','success')
        except Exception as e:flash(str(e),'danger')
    f=db.faculty();s=db.subjects();st=db.students()
    counts={int(fid):int((st.faculty_id==fid).sum()) for fid in f.faculty_id}
    return render_template('manage.html',faculty=f.to_dict('records'),subjects=s.to_dict('records'),counts=counts)

@bp.route('/import',methods=['GET','POST'])
def import_data():
    if not guard('Admin','Faculty'):return redirect(url_for('main.dashboard'))
    if request.method=='POST':
        f=request.files.get('file')
        if not f:flash('Choose a CSV or Excel file.','danger');return redirect(request.url)
        try:
            df=pd.read_excel(f) if secure_filename(f.filename).lower().endswith(('.xlsx','.xls')) else pd.read_csv(f);df.columns=[str(c).strip().lower() for c in df.columns];kind=request.form['kind'];count=0
            required={'students':['name','roll_number','course','semester','faculty_id'],'attendance':['student_id','subject_id','att_date','status'],'marks':['student_id','subject_id','exam_type','score']}[kind]
            missing=[c for c in required if c not in df.columns]
            if missing:raise ValueError('Missing columns: '+', '.join(missing))
            for _,x in df.iterrows():
                if kind=='students':db.add_student(x['name'],x['roll_number'],x['course'],int(x['semester']),int(x['faculty_id']))
                elif kind=='attendance':db.add_attendance(int(x['student_id']),int(x['subject_id']),str(x['att_date'])[:10],x['status'])
                else:db.add_marks(int(x['student_id']),int(x['subject_id']),x['exam_type'],x['score'])
                count+=1
            flash(f'Imported {count} records.','success')
        except Exception as e:flash(str(e),'danger')
    return render_template('import.html')

@bp.route('/feedback',methods=['GET','POST'])
def feedback():
    if not guard():return redirect(url_for('main.login_page'))
    if request.method=='POST':
        try:db.feedback_insert(user().get('roll_number'),request.form['subject'],request.form['message']);flash('Feedback/query submitted.','success')
        except Exception as e:flash(str(e),'danger')
    try:rows=db.feedback_all()
    except Exception as e:rows=[]
    return render_template('feedback.html',rows=rows)
@bp.route('/export')
def export_data():
    if not guard('Admin','Faculty'):return redirect(url_for('main.dashboard'))
    s,a,m,r=load();out=io.StringIO();r.to_csv(out,index=False);return Response(out.getvalue(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=spas_analytics.csv'})
@bp.app_errorhandler(404)
def not_found(e):return render_template('error.html',message='Page not found.'),404
