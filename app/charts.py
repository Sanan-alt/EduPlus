import io,base64
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
def img(fig):
    b=io.BytesIO();fig.tight_layout();fig.savefig(b,format='png',dpi=120,bbox_inches='tight');plt.close(fig);return 'data:image/png;base64,'+base64.b64encode(b.getvalue()).decode()
def make(df):
    out={};fig,ax=plt.subplots(figsize=(7,4));sns.scatterplot(data=df,x='attendance_pct',y='average_marks',hue='risk',s=80,ax=ax) if not df.empty else ax.text(.5,.5,'No data',ha='center');ax.set_title('Attendance vs Average Marks');out['scatter']=img(fig)
    fig,ax=plt.subplots(figsize=(7,4));counts=df.risk.value_counts().reindex(['At Risk','Average','Good']).fillna(0) if not df.empty else [];sns.barplot(x=list(counts.index) if len(counts) else [],y=list(counts.values) if len(counts) else [],ax=ax);ax.set_title('Students by Risk Category');out['risk']=img(fig);return out
def confusion(cm):
    fig,ax=plt.subplots(figsize=(5,4));
    if cm is None:ax.text(.5,.5,'Evaluation unavailable',ha='center');ax.axis('off')
    else:sns.heatmap(cm,annot=True,fmt='d',cmap='Blues',xticklabels=['At Risk','Average','Good'],yticklabels=['At Risk','Average','Good'],ax=ax)
    ax.set_title('ML Confusion Matrix');return img(fig)
