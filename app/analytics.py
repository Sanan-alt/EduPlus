import pandas as pd

def build(st,a,m):
    if st.empty:return pd.DataFrame()
    r=st[['student_id','name','roll_number','course','semester']].copy()
    if a.empty:r['attendance_pct']=0
    else:
        x=a.copy();x['present']=(x.status.str.lower()=='present').astype(int);z=x.groupby('student_id').agg(total=('status','size'),present=('present','sum'),leave=('status',lambda s:(s.str.lower()=='leave').sum())).reset_index();z['attendance_pct']=(100*z.present/z.total).round(2);r=r.merge(z[['student_id','attendance_pct','leave']],on='student_id',how='left').rename(columns={'leave':'leave_days'})
    if m.empty:r['average_marks']=0;r['submission_rate']=0
    else:
        x=m.copy();x['score']=pd.to_numeric(x.score,errors='coerce');z=x.groupby('student_id').score.mean().reset_index(name='average_marks');ass=x[x.exam_type=='Assignment']
        if ass.empty:q=pd.DataFrame(columns=['student_id','submission_rate'])
        else:
            sub=ass.groupby('student_id').score.apply(lambda s:s.notna().sum()).reset_index(name='submitted');sj=ass.groupby('student_id').subject_id.nunique().reset_index(name='subjects');q=sub.merge(sj,on='student_id');q['submission_rate']=(100*q.submitted/(q.subjects*5)).clip(0,100).round(2);q=q[['student_id','submission_rate']]
        r=r.merge(z,on='student_id',how='left').merge(q,on='student_id',how='left')
    if 'leave_days' not in r:r['leave_days']=0
    for c in ['attendance_pct','average_marks','submission_rate','leave_days']:r[c]=pd.to_numeric(r[c],errors='coerce').fillna(0)
    r['risk']=r.apply(risk_label,axis=1);return r

def risk_label(r):
    risk=(r.attendance_pct<60)*2+(r.average_marks<50)*2+(r.submission_rate<60)
    good=(r.attendance_pct>=80)+(r.average_marks>=70)+(r.submission_rate>=80)
    if risk>=3:return 'At Risk'
    if good>=2 and risk==0:return 'Good'
    return 'Average'

def class_summary(st,a,m):
    r=build(st,a,m)
    return r.groupby(['course','semester'],as_index=False).agg(avg_attendance=('attendance_pct','mean'),avg_marks=('average_marks','mean')).round(2) if not r.empty else r
