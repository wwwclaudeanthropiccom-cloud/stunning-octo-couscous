"""Educational UCI Mushroom classifier. Never use for real-world mushroom safety decisions."""
import joblib
import pandas as pd
from ucimlrepo import fetch_ucirepo
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

dataset = fetch_ucirepo(id=73)
X = dataset.data.features.copy().replace("?", pd.NA)
y = dataset.data.targets.iloc[:, 0].copy()
columns = list(X.columns)
preprocess = ColumnTransformer([("categorical", Pipeline([
    ("imputer", SimpleImputer(strategy="most_frequent")),
    ("onehot", OneHotEncoder(handle_unknown="ignore")),
]), columns)])
model = Pipeline([
    ("preprocess", preprocess),
    ("classifier", RandomForestClassifier(n_estimators=300, random_state=42, class_weight="balanced", n_jobs=-1)),
])
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.20, random_state=42, stratify=y)
model.fit(X_train, y_train)
pred = model.predict(X_test)
print(f"Rows: {len(X):,}; features: {X.shape[1]}; train: {len(X_train):,}; test: {len(X_test):,}")
print(f"Accuracy: {accuracy_score(y_test, pred):.4f}")
print(f"Poisonous precision: {precision_score(y_test, pred, pos_label='p'):.4f}")
print(f"Poisonous recall: {recall_score(y_test, pred, pos_label='p'):.4f}")
print(f"Poisonous F1: {f1_score(y_test, pred, pos_label='p'):.4f}")
print(classification_report(y_test, pred, labels=["e", "p"], target_names=["edible (e)", "poisonous (p)"]))
print("Confusion matrix (true rows, predicted columns; e,p):")
print(confusion_matrix(y_test, pred, labels=["e", "p"]))
joblib.dump(model, "mushroom_random_forest.joblib")
print("Saved mushroom_random_forest.joblib")
print("SAFETY: Educational data only. Never use this model to decide whether a real mushroom is safe to eat.")
