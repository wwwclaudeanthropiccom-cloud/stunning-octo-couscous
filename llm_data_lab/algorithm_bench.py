"""Reproducible, leakage-aware tabular classification benchmark suite."""
from __future__ import annotations
import hashlib, json, platform, time
from dataclasses import asdict, dataclass
from typing import Any
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import ExtraTreesClassifier, GradientBoostingClassifier, HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

@dataclass(frozen=True)
class CandidateResult:
    name: str
    cv_macro_f1_mean: float
    cv_macro_f1_std: float
    holdout_accuracy: float
    holdout_balanced_accuracy: float
    holdout_macro_f1: float
    holdout_macro_precision: float
    holdout_macro_recall: float
    fit_seconds: float

def dataset_fingerprint(X: pd.DataFrame, y: pd.Series) -> str:
    frame = X.copy(); frame["__target__"] = y
    return hashlib.sha256(frame.to_csv(index=False, lineterminator="\\n").encode("utf-8")).hexdigest()

def _pipeline(X: pd.DataFrame, estimator: Any, scale_numeric: bool) -> Pipeline:
    categorical = list(X.select_dtypes(include=["object", "category", "bool", "string"]).columns)
    numeric = [column for column in X.columns if column not in categorical]
    transformers = []
    if categorical:
        transformers.append(("categorical", Pipeline([("impute", SimpleImputer(strategy="most_frequent")), ("onehot", OneHotEncoder(handle_unknown="ignore"))]), categorical))
    if numeric:
        steps = [("impute", SimpleImputer(strategy="median"))]
        if scale_numeric: steps.append(("scale", StandardScaler()))
        transformers.append(("numeric", Pipeline(steps), numeric))
    if not transformers: raise ValueError("X must contain at least one feature column")
    return Pipeline([("preprocess", ColumnTransformer(transformers, remainder="drop", sparse_threshold=0.0)), ("model", estimator)])

def classifier_candidates(random_state: int = 42) -> dict[str, tuple[Any, bool]]:
    return {
        "Prior baseline": (DummyClassifier(strategy="prior"), False),
        "Logistic regression": (LogisticRegression(max_iter=2000, class_weight="balanced", random_state=random_state), True),
        "Random forest": (RandomForestClassifier(n_estimators=250, min_samples_leaf=2, class_weight="balanced", random_state=random_state, n_jobs=1), False),
        "Extra trees": (ExtraTreesClassifier(n_estimators=250, min_samples_leaf=2, class_weight="balanced", random_state=random_state, n_jobs=1), False),
        "Gradient boosting": (GradientBoostingClassifier(random_state=random_state), False),
        "Histogram gradient boosting": (HistGradientBoostingClassifier(max_iter=150, random_state=random_state), False),
        "MLP neural network": (MLPClassifier(hidden_layer_sizes=(64, 32), early_stopping=True, max_iter=400, random_state=random_state), True),
    }

def benchmark_classifiers(X: pd.DataFrame, y: pd.Series, *, candidates: list[str] | None = None, test_size: float = 0.25, cv_folds: int = 5, random_state: int = 42) -> dict[str, Any]:
    """Rank by training-partition stratified CV macro-F1; holdout is report-only."""
    if not isinstance(X, pd.DataFrame) or not isinstance(y, pd.Series): raise TypeError("X must be a pandas DataFrame and y a pandas Series")
    if len(X) != len(y) or len(X) < 20 or y.nunique() < 2: raise ValueError("need matching X/y with at least 20 rows and 2 classes")
    if not 0.05 <= test_size <= 0.5: raise ValueError("test_size must be between 0.05 and 0.5")
    if X.isna().all(axis=None): raise ValueError("all feature values are missing")
    if y.isna().any(): raise ValueError("target contains missing values; clean it explicitly")
    if int(y.value_counts().min()) < 3: raise ValueError("each class needs at least 3 rows for stratified holdout and CV")
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=test_size, random_state=random_state, stratify=y)
    folds = min(cv_folds, int(y_train.value_counts().min()))
    if folds < 2: raise ValueError("not enough training rows per class for cross-validation")
    cv = StratifiedKFold(n_splits=folds, shuffle=True, random_state=random_state)
    available = classifier_candidates(random_state); chosen = candidates or list(available)
    unknown = sorted(set(chosen) - available.keys())
    if unknown: raise ValueError(f"unknown candidates: {unknown}")
    results = []
    for name in chosen:
        estimator, scale = available[name]; model = _pipeline(X_train, estimator, scale)
        cv_result = cross_validate(model, X_train, y_train, cv=cv, scoring="f1_macro", n_jobs=1, error_score="raise")
        started = time.perf_counter(); model.fit(X_train, y_train); fit_seconds = time.perf_counter() - started
        prediction = model.predict(X_test)
        results.append(CandidateResult(name, float(np.mean(cv_result["test_score"])), float(np.std(cv_result["test_score"])),
            float(accuracy_score(y_test, prediction)), float(balanced_accuracy_score(y_test, prediction)),
            float(f1_score(y_test, prediction, average="macro", zero_division=0)),
            float(precision_score(y_test, prediction, average="macro", zero_division=0)),
            float(recall_score(y_test, prediction, average="macro", zero_division=0)), float(fit_seconds)))
    results.sort(key=lambda item: item.cv_macro_f1_mean, reverse=True)
    return {"schema_version":"1.0","task":"classification","dataset_sha256":dataset_fingerprint(X,y),
        "dataset":{"rows":int(len(X)),"features":int(X.shape[1]),"classes":int(y.nunique())},
        "protocol":{"test_size":test_size,"random_state":random_state,"cv":"StratifiedKFold","cv_folds":folds,
        "selection_metric":"mean cross-validation macro-F1","holdout_policy":"report-only; not used for model selection"},
        "environment":{"python":platform.python_version(),"scikit_learn":sklearn.__version__},
        "results":[asdict(item) for item in results],"selected_candidate":results[0].name,
        "selection_warning":"Benchmark candidate only. Validate domain suitability, calibration, fairness, robustness, and operational risks before deployment."}

def write_report(report: dict[str, Any], path: str) -> None:
    with open(path,"w",encoding="utf-8") as handle: json.dump(report,handle,indent=2,sort_keys=True); handle.write("\\n")
