from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score,confusion_matrix
FEATURES=['attendance_pct','average_marks','submission_rate'];LABELS=['At Risk','Average','Good']
def train(df):
    if len(df)<6:raise ValueError('At least 6 students are recommended for ML training.')
    x=df.copy();model=RandomForestClassifier(n_estimators=200,random_state=42,class_weight='balanced');counts=x.risk.value_counts()
    if len(counts)>=2 and counts.min()>=2:
        Xtr,Xte,ytr,yte=train_test_split(x[FEATURES],x.risk,test_size=.25,random_state=42,stratify=x.risk);model.fit(Xtr,ytr);p=model.predict(Xte);return model,accuracy_score(yte,p),confusion_matrix(yte,p,labels=LABELS)
    model.fit(x[FEATURES],x.risk);return model,None,None
def predict(model,df):
    x=df.copy();x['risk']=model.predict(x[FEATURES]);return x
