"""Train reproducible baseline models from data/raw and register results for Atlas."""
from __future__ import annotations
import hashlib, json, sqlite3
from pathlib import Path
import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import accuracy_score, f1_score, mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
RAW, MODELS, REPORTS = ROOT/"data/raw", ROOT/"models", ROOT/"reports"
DB = ROOT/"atlas/retention.sqlite3"

def main():
    MODELS.mkdir(parents=True, exist_ok=True); REPORTS.mkdir(parents=True, exist_ok=True); DB.parent.mkdir(parents=True, exist_ok=True)
    records=[]
    for path in sorted(RAW.glob("*.csv")):
        if path.name == "manifest.json": continue
        df=pd.read_csv(path)
        if df.empty or len(df.columns)<2: continue
        target=df.columns[-1]
        X=df.drop(columns=[target]); y=df[target]
        if y.isna().all(): continue
        task="regression" if path.stem=="diabetes" else "classification"
        if task=="classification" and y.nunique()<2: continue
        numeric=list(X.select_dtypes(include=["number","bool"]).columns)
        categorical=[c for c in X.columns if c not in numeric]
        transformers=[]
        if numeric:
            transformers.append(("num",Pipeline([("impute",SimpleImputer(strategy="median")),("scale",StandardScaler())]),numeric))
        if categorical:
            transformers.append(("cat",Pipeline([("impute",SimpleImputer(strategy="most_frequent")),("encode",OneHotEncoder(handle_unknown="ignore"))]),categorical))
        prep=ColumnTransformer(transformers)
        model=RandomForestRegressor(n_estimators=250,random_state=42,n_jobs=-1) if task=="regression" else RandomForestClassifier(n_estimators=250,random_state=42,n_jobs=-1,class_weight="balanced" if y.nunique()<20 else None)
        pipe=Pipeline([("preprocess",prep),("model",model)])
        stratify=y if task=="classification" and y.value_counts().min()>=2 else None
        Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=0.2,random_state=42,stratify=stratify)
        pipe.fit(Xtr,ytr); pred=pipe.predict(Xte)
        metrics=({"accuracy":float(accuracy_score(yte,pred)),"f1_weighted":float(f1_score(yte,pred,average="weighted"))} if task=="classification" else {"mae":float(mean_absolute_error(yte,pred)),"rmse":float(mean_squared_error(yte,pred)**0.5),"r2":float(r2_score(yte,pred))})
        model_path=MODELS/f"{path.stem}.joblib"; joblib.dump(pipe,model_path)
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        record={"dataset":path.stem,"task":task,"rows":int(len(df)),"features":int(X.shape[1]),"target":str(target),"metrics":metrics,"model_path":str(model_path.relative_to(ROOT)),"dataset_sha256":digest}
        records.append(record); print(json.dumps(record))
    report={"project":"LLM LAB / Atlas","method":"80/20 holdout; random_state=42; RandomForest baseline","experiments":records}
    (REPORTS/"atlas_training_report.json").write_text(json.dumps(report,indent=2)+"\n")
    with sqlite3.connect(DB) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS experiments (dataset TEXT PRIMARY KEY, task TEXT NOT NULL, rows INTEGER NOT NULL, features INTEGER NOT NULL, target TEXT NOT NULL, metrics_json TEXT NOT NULL, model_path TEXT NOT NULL, dataset_sha256 TEXT NOT NULL)""")
        for r in records:
            con.execute("INSERT OR REPLACE INTO experiments VALUES (?,?,?,?,?,?,?,?)",(r["dataset"],r["task"],r["rows"],r["features"],r["target"],json.dumps(r["metrics"]),r["model_path"],r["dataset_sha256"]))
    print(f"Atlas registered {len(records)} experiments in {DB.relative_to(ROOT)}")

if __name__=="__main__": main()
