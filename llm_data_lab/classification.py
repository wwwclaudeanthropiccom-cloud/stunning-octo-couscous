"""Mixed-type classification baselines with CV, metrics, model and report retention."""
from __future__ import annotations
import argparse, hashlib, json, sqlite3
from datetime import datetime, timezone
from pathlib import Path
import joblib, pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier, ExtraTreesClassifier, GradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, classification_report
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
ROOT=Path(__file__).resolve().parent
DB=ROOT/'retention.sqlite'; MODEL_DIR=ROOT/'models'; REPORT_DIR=ROOT/'reports'
def fingerprint(frame):
    return hashlib.sha256(frame.to_csv(index=False,lineterminator='\\n').encode()).hexdigest()
def make_pipeline(X, name):
    cats=list(X.select_dtypes(include=['object','category','bool']).columns); nums=[c for c in X.columns if c not in cats]; tr=[]
    if cats: tr.append(('cat',Pipeline([('impute',SimpleImputer(strategy='most_frequent')),('onehot',OneHotEncoder(handle_unknown='ignore'))]),cats))
    if nums:
        steps=[('impute',SimpleImputer(strategy='median'))]
        if name=='Logistic Regression': steps.append(('scale',StandardScaler()))
        tr.append(('num',Pipeline(steps),nums))
    estimators={'Random Forest':RandomForestClassifier(n_estimators=300,random_state=42,n_jobs=-1,class_weight='balanced'),'Extra Trees':ExtraTreesClassifier(n_estimators=300,random_state=42,n_jobs=-1,class_weight='balanced'),'Logistic Regression':LogisticRegression(max_iter=2000,class_weight='balanced'),'Gradient Boosting':GradientBoostingClassifier(random_state=42)}
    return Pipeline([('prep',ColumnTransformer(tr,sparse_threshold=0.0)),('model',estimators[name])])
def run(csv_path,target,name=None,models=None,cv=5):
    frame=pd.read_csv(csv_path,na_values=['?','NA','']); frame=frame.dropna(subset=[target]); y=frame.pop(target); X=frame
    if len(X)<20 or y.nunique()<2: raise ValueError('need >=20 rows and >=2 classes')
    digest=fingerprint(pd.concat([X,y.rename(target)],axis=1)); strat=y if y.value_counts().min()>=2 else None
    Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=.25,random_state=42,stratify=strat); folds=min(cv,int(ytr.value_counts().min()))
    if folds<2: raise ValueError('insufficient rows per class for CV')
    splitter=StratifiedKFold(n_splits=folds,shuffle=True,random_state=42); MODEL_DIR.mkdir(exist_ok=True); REPORT_DIR.mkdir(exist_ok=True); out=[]
    for n in (models or ['Random Forest','Extra Trees','Logistic Regression']):
        pipe=make_pipeline(X,n); scores=cross_validate(pipe,Xtr,ytr,cv=splitter,scoring='accuracy',n_jobs=1); pipe.fit(Xtr,ytr); pred=pipe.predict(Xte)
        eid=Path(csv_path).stem.lower().replace(' ','_')+'_'+n.lower().replace(' ','_'); mp=MODEL_DIR/(eid+'.joblib'); rp=REPORT_DIR/(eid+'.json'); joblib.dump(pipe,mp)
        report={'experiment_id':eid,'dataset':name or Path(csv_path).stem,'task':'classification','model':n,'rows':len(X),'features':X.shape[1],'target':target,'dataset_sha256':digest,'metrics':{'holdout_accuracy':float(accuracy_score(yte,pred)),'precision_macro':float(precision_score(yte,pred,average='macro',zero_division=0)),'recall_macro':float(recall_score(yte,pred,average='macro',zero_division=0)),'f1_macro':float(f1_score(yte,pred,average='macro',zero_division=0)),'cv_accuracy_mean':float(scores['test_score'].mean()),'cv_accuracy_std':float(scores['test_score'].std())},'classification_report':classification_report(yte,pred,output_dict=True,zero_division=0),'split':{'test_size':.25,'random_state':42,'cv_folds':folds},'artifacts':{'model':str(mp.relative_to(ROOT)),'report':str(rp.relative_to(ROOT))}}
        rp.write_text(json.dumps(report,indent=2))
        with sqlite3.connect(DB) as con:
            con.execute('''CREATE TABLE IF NOT EXISTS experiments (experiment_id TEXT PRIMARY KEY,created_utc TEXT NOT NULL,dataset_name TEXT NOT NULL,dataset_source TEXT NOT NULL,task TEXT NOT NULL,model_name TEXT NOT NULL,n_rows INTEGER NOT NULL,n_features INTEGER NOT NULL,target_name TEXT NOT NULL,test_metric_name TEXT NOT NULL,test_metric_value REAL NOT NULL,cv_metric_name TEXT NOT NULL,cv_metric_mean REAL NOT NULL,cv_metric_std REAL NOT NULL,dataset_sha256 TEXT NOT NULL,model_path TEXT NOT NULL,report_path TEXT NOT NULL,notes TEXT)''')
            con.execute('INSERT OR REPLACE INTO experiments VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(eid,datetime.now(timezone.utc).isoformat(),report['dataset'],str(Path(csv_path).resolve()),'classification',n,len(X),X.shape[1],target,'accuracy',report['metrics']['holdout_accuracy'],f'{folds}-fold CV accuracy',report['metrics']['cv_accuracy_mean'],report['metrics']['cv_accuracy_std'],digest,str(mp),str(rp),'Educational benchmark; not production validation.'))
        out.append(report)
    return out
def main():
    p=argparse.ArgumentParser(); p.add_argument('--input',required=True); p.add_argument('--target',required=True); p.add_argument('--name'); p.add_argument('--models',nargs='+',choices=['Random Forest','Extra Trees','Logistic Regression','Gradient Boosting']); a=p.parse_args(); print(json.dumps(run(a.input,a.target,a.name,a.models),indent=2))
if __name__=='__main__': main()
