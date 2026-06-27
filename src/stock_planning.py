# -*- coding: utf-8 -*-
"""
stock_planning.py

Converts dish-level demand (actual or forecasted) into WEEKLY INGREDIENT
PURCHASE QUANTITIES using the BOM (bill of materials), then compares three
ordering strategies to quantify the value of demand-based planning:

1) NAIVE        : "order what we used last week" (lag-1 actual usage) --
                  this approximates how a kitchen without forecasting plans.
2) FORECAST     : order based on the model's predicted demand for the week.
3) FORECAST+SS  : forecast + a safety-stock buffer (% margin) to protect
                  against under-ordering / stockouts.

For each strategy we measure, per ingredient-week:
- OVERBUY   = max(planned - actual_used, 0)   -> wasted/overbought stock
- SHORTFALL = max(actual_used - planned, 0)    -> under-ordering risk

This directly operationalises the "Demand-Based Stock Planning" half of the
thesis title using real output from the forecasting model, not a separate
unconnected claim.
"""
import numpy as np
import pandas as pd


def dish_to_ingredient_demand(dish_qty_df: pd.DataFrame, bom: pd.DataFrame, qty_col: str) -> pd.DataFrame:
    """
    dish_qty_df: columns [date, week_index, dish, qty_col]
    bom: columns [dish, ingredient, qty_per_portion]
    Returns: [date, week_index, ingredient, ingredient_qty]
    """
    merged = dish_qty_df.merge(bom, on="dish", how="left")
    merged["ingredient_qty"] = merged[qty_col] * merged["qty_per_portion"]
    out = merged.groupby(["date", "week_index", "ingredient"], as_index=False)["ingredient_qty"].sum()
    return out


def weekly_ingredient_totals(daily_ingredient_df: pd.DataFrame) -> pd.DataFrame:
    return (daily_ingredient_df.groupby(["week_index", "ingredient"], as_index=False)["ingredient_qty"]
            .sum().rename(columns={"ingredient_qty": "weekly_qty"}))


def build_naive_plan(weekly_actual: pd.DataFrame) -> pd.DataFrame:
    """Naive plan for week W = actual usage in week W-1 (per ingredient)."""
    plan = weekly_actual.copy()
    plan["week_index"] = plan["week_index"] + 1  # this becomes the plan FOR next week
    plan = plan.rename(columns={"weekly_qty": "planned_qty"})
    return plan


def evaluate_plan(plan: pd.DataFrame, actual: pd.DataFrame, label: str) -> dict:
    merged = plan.merge(actual, on=["week_index", "ingredient"], how="inner")
    merged["overbuy"] = (merged["planned_qty"] - merged["weekly_qty"]).clip(lower=0)
    merged["shortfall"] = (merged["weekly_qty"] - merged["planned_qty"]).clip(lower=0)
    return {
        "strategy": label,
        "total_overbuy": float(merged["overbuy"].sum()),
        "total_shortfall": float(merged["shortfall"].sum()),
        "weeks_evaluated": int(merged["week_index"].nunique()),
        "ingredients_evaluated": int(merged["ingredient"].nunique()),
        "avg_overbuy_per_week": float(merged.groupby("week_index")["overbuy"].sum().mean()),
        "avg_shortfall_per_week": float(merged.groupby("week_index")["shortfall"].sum().mean()),
    }, merged


def run_stock_planning_comparison(valid_df: pd.DataFrame, bom: pd.DataFrame,
                                   safety_stock_pct: float = 0.10) -> tuple[pd.DataFrame, dict]:
    """
    valid_df must contain: date, week_index, dish, quantity (actual), pred_quantity (forecast)
    """
    actual_daily_ing = dish_to_ingredient_demand(
        valid_df[["date", "week_index", "dish", "quantity"]], bom, qty_col="quantity"
    )
    forecast_daily_ing = dish_to_ingredient_demand(
        valid_df[["date", "week_index", "dish", "pred_quantity"]], bom, qty_col="pred_quantity"
    )

    actual_weekly = weekly_ingredient_totals(actual_daily_ing)
    forecast_weekly = weekly_ingredient_totals(forecast_daily_ing).rename(
        columns={"weekly_qty": "planned_qty"}
    )

    # Strategy 1: Naive (lag-1 actual)
    naive_plan = build_naive_plan(actual_weekly)
    m_naive, detail_naive = evaluate_plan(naive_plan, actual_weekly, "Naive (last week's usage)")

    # Strategy 2: Forecast-based
    m_fc, detail_fc = evaluate_plan(forecast_weekly, actual_weekly, "Forecast-based")

    # Strategy 3: Forecast + safety stock buffer
    ss_plan = forecast_weekly.copy()
    ss_plan["planned_qty"] = ss_plan["planned_qty"] * (1 + safety_stock_pct)
    m_ss, detail_ss = evaluate_plan(ss_plan, actual_weekly, f"Forecast + {int(safety_stock_pct*100)}% safety stock")

    summary = pd.DataFrame([m_naive, m_fc, m_ss])
    summary["overbuy_reduction_vs_naive_pct"] = (
        (summary.loc[0, "total_overbuy"] - summary["total_overbuy"]) / summary.loc[0, "total_overbuy"] * 100
    )
    summary["shortfall_change_vs_naive_pct"] = (
        (summary["total_shortfall"] - summary.loc[0, "total_shortfall"]) / max(summary.loc[0, "total_shortfall"], 1e-9) * 100
    )

    details = {"naive": detail_naive, "forecast": detail_fc, "forecast_ss": detail_ss}
    return summary, details


if __name__ == "__main__":
    import joblib

    eng = pd.read_csv("features_engineered.csv", parse_dates=["date"])
    bom = pd.read_csv("bom.csv")

    # Recreate the same time split used in train_compare.py
    cutoff = eng["date"].quantile(0.8, interpolation="nearest")
    valid = eng[eng["date"] > cutoff].copy()

    model = joblib.load("best_model_CatBoost.joblib")
    cat_cols = ["dish", "category", "tier", "day_of_week"]
    num_cols = [c for c in valid.columns if c not in cat_cols + ["date", "quantity"]]
    X_valid = valid[cat_cols + num_cols].copy()
    for c in cat_cols:
        X_valid[c] = X_valid[c].astype(str)
    valid["pred_quantity"] = np.clip(model.predict(X_valid), 0, None)

    summary, details = run_stock_planning_comparison(valid, bom, safety_stock_pct=0.10)
    pd.set_option("display.width", 160)
    print(summary.to_string(index=False))
    summary.to_csv("stock_planning_comparison.csv", index=False)
