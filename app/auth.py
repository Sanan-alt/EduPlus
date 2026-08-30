import pandas as pd
from . import db
from .config import *
def login(role,identifier,password):
    if role=='Admin':
        if identifier.lower()==ADMIN_USERNAME and password==ADMIN_PASSWORD: return {'role':'Admin','display_name':'Administrator','username':identifier}
        try:
            from werkzeug.security import check_password_hash
            a=db.admins();m=a[a.username.astype(str).str.lower()==identifier.strip().lower()]
            if not m.empty and check_password_hash(str(m.iloc[0].password_hash),password): return {'role':'Admin','display_name':m.iloc[0]['display_name'],'username':m.iloc[0].username}
        except Exception: pass
        return None
    if role=='Student':
        if password!=STUDENT_PASSWORD:return None
        s=db.students();m=s[s.roll_number.astype(str).str.lower()==identifier.strip().lower()]
        if m.empty:return None
        r=m.iloc[0];return {'role':'Student','student_id':int(r.student_id),'roll_number':r.roll_number,'faculty_id':int(r.faculty_id) if pd.notna(r.faculty_id) else None,'display_name':r['name']}
    if role=='Faculty':
        if password!=FACULTY_PASSWORD:return None
        f=db.faculty();m=f[f.name.astype(str).str.lower()==identifier.strip().lower()]
        if m.empty:return None
        r=m.iloc[0];return {'role':'Faculty','faculty_id':int(r.faculty_id),'display_name':r['name']}
