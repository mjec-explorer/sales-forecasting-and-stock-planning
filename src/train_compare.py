# -*- coding: utf-8 -*-
"""
train_compare.py

Trains and evaluates 3 models on 2 feature sets (baseline vs engineered),
using a strict time-based 80/20 split (no leakage). Reuses the same
evaluation philosophy validated against a real-world B2B catering reference dataset:
WAPE as the primary thesis metric, MAE and RMSE reported alongside.

Models:
- Ridge              : interpretable linear baseline
- LightGBM Regressor : fast gradient boosting, handles categoricals via encoding
- CatBoost Regressor : gradient boosting with native categorical support
                       (best performer on the real dataset's after-FE results)
"""
import numpy as np
import pandas as pd
import joblib

from sklearn.linear_model import Ridge
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error

import lightgbm as lgb
from catboost import CatBoostRegressor

SEED = 42
TARGET = "quantity"
CAT_COLS = ["dish", "category", "tier", "day_of_week"]


def wape(y_true, y_pred, eps=1e-9):
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    return float(np.sum(np.abs(y_true - y_pred)) / max(np.sum(np.abs(y_true)), eps))


def eval_metrics(y_true, y_pred):
    return {
        "MAE": float(mean_absolute_error(y_true, y_pred)),
        "RMSE": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "WAPE": float(wape(y_true, y_pred)),
    }


def time_split(df: pd.DataFrame, frac=0.8):
    df = df.sort_values("date")
    cutoff = df["date"].quantile(frac, interpolation="nearest")
    train = df[df["date"] <= cutoff].copy()
    valid = df[df["date"] > cutoff].copy()
    return train, valid, cutoff


def make_sklearn_pipeline(model, cat_cols, num_cols):
    pre = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore"), cat_cols),
        ("num", SimpleImputer(strategy="median"), num_cols),
    ])
    return Pipeline([("pre", pre), ("model", model)])


def get_feature_cols(df):
    drop_cols = {"date", TARGET}
    cat_cols = [c for c in CAT_COLS if c in df.columns]
    num_cols = [c for c in df.columns if c not in drop_cols and c not in cat_cols]
    return cat_cols, num_cols


def train_eval_ridge(train, valid):
    cat_cols, num_cols = get_feature_cols(train)
    pipe = make_sklearn_pipeline(Ridge(alpha=1.0, random_state=SEED), cat_cols, num_cols)
    pipe.fit(train.drop(columns=[TARGET, "date"]), train[TARGET])
    pred = pipe.predict(valid.drop(columns=[TARGET, "date"]))
    pred = np.clip(pred, 0, None)
    return eval_metrics(valid[TARGET], pred), pipe, pred


def train_eval_lgbm(train, valid):
    cat_cols, num_cols = get_feature_cols(train)
    X_train = train[cat_cols + num_cols].copy()
    X_valid = valid[cat_cols + num_cols].copy()
    for c in cat_cols:
        X_train[c] = X_train[c].astype("category")
        X_valid[c] = X_valid[c].astype("category").cat.set_categories(X_train[c].cat.categories)
    model = lgb.LGBMRegressor(
        objective="poisson", n_estimators=600, learning_rate=0.04,
        num_leaves=31, random_state=SEED, verbosity=-1
    )
    model.fit(X_train, train[TARGET], categorical_feature=cat_cols)
    pred = np.clip(model.predict(X_valid), 0, None)
    return eval_metrics(valid[TARGET], pred), model, pred


def train_eval_catboost(train, valid):
    cat_cols, num_cols = get_feature_cols(train)
    X_train = train[cat_cols + num_cols].copy()
    X_valid = valid[cat_cols + num_cols].copy()
    for c in cat_cols:
        X_train[c] = X_train[c].astype(str)
        X_valid[c] = X_valid[c].astype(str)
    model = CatBoostRegressor(
        depth=6, learning_rate=0.05, n_estimators=800, loss_function="MAE",
        random_state=SEED, verbose=False
    )
    cat_idx = [X_train.columns.get_loc(c) for c in cat_cols]
    model.fit(X_train, train[TARGET], cat_features=cat_idx)
    pred = np.clip(model.predict(X_valid), 0, None)
    return eval_metrics(valid[TARGET], pred), model, pred


def run_feature_set(name, df):
    train, valid, cutoff = time_split(df)
    results = []
    pipes = {}

    m, pipe, _ = train_eval_ridge(train, valid)
    m.update({"model": "Ridge", "feature_set": name}); results.append(m); pipes[("Ridge", name)] = pipe

    m, model, _ = train_eval_lgbm(train, valid)
    m.update({"model": "LightGBM", "feature_set": name}); results.append(m); pipes[("LightGBM", name)] = model

    m, model, _ = train_eval_catboost(train, valid)
    m.update({"model": "CatBoost", "feature_set": name}); results.append(m); pipes[("CatBoost", name)] = model

    return pd.DataFrame(results), pipes, cutoff


if __name__ == "__main__":
    base = pd.read_csv("features_baseline.csv", parse_dates=["date"])
    eng = pd.read_csv("features_engineered.csv", parse_dates=["date"])

    res_base, pipes_base, cutoff_b = run_feature_set("before_FE", base)
    res_eng, pipes_eng, cutoff_e = run_feature_set("after_FE", eng)

    results_df = pd.concat([res_base, res_eng], ignore_index=True)
    results_df = results_df[["model", "feature_set", "MAE", "RMSE", "WAPE"]].sort_values(
        ["feature_set", "WAPE"]
    )
    print(results_df.to_string(index=False))
    results_df.to_csv("model_comparison_results.csv", index=False)

    best_row = res_eng.sort_values("WAPE").iloc[0]
    print(f"\nBest model on engineered features: {best_row['model']} (WAPE={best_row['WAPE']:.3f})")

    best_model_name = best_row["model"]
    joblib.dump(pipes_eng[(best_model_name, "after_FE")], f"best_model_{best_model_name}.joblib")
    print(f"Saved best_model_{best_model_name}.joblib")
