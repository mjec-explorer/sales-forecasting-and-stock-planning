# -*- coding: utf-8 -*-
"""
generate_dataset.py

Generates a 2-year synthetic daily sales dataset for a single Berlin-style
corporate catering kitchen, designed to support BOTH halves of the thesis title:
  1) Daily Sales Forecasting  -> orders.csv
  2) Demand-Based Stock Planning -> bom.csv (recipe table, used downstream)

Design choices (documented for the thesis Methodology section):
- Business days only (Mon-Fri), matching real B2B corporate lunch delivery.
- 20 dishes total: 4 core (near-daily, highest volume), 6 regular, 7 rotating,
  3 introduced mid-timeline (cold-start dishes).
- Each day, a subset of the catalog is "on the menu" (rotating weekly menu).
  Core dishes have high inclusion probability; rotating dishes lower.
- Demand = base_demand x weekday_effect x weather_effect x holiday_effect
           x trend_effect x ramp_up_effect, then sampled from a Negative
           Binomial distribution (captures over-dispersion / burstiness
           better than Poisson for real order counts).
- Weather is itself simulated: seasonal sinusoid + noise (Berlin-like climate).
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from datetime import date, timedelta
import holidays

from catalog import DISH_CATALOG

SEED = 42
rng = np.random.default_rng(SEED)

START_DATE = date(2024, 1, 1)
N_WEEKS = 104  # 2 years
END_DATE = START_DATE + timedelta(weeks=N_WEEKS)

DE_BE_HOLIDAYS = holidays.Germany(years=range(START_DATE.year, END_DATE.year + 1), subdiv="BE")


# ----------------------------------------------------------------------
# 1) Business day calendar
# ----------------------------------------------------------------------
def build_business_days(start: date, end: date) -> pd.DataFrame:
    all_days = pd.date_range(start, end, freq="D")
    df = pd.DataFrame({"date": all_days})
    df["dow"] = df["date"].dt.weekday  # 0=Mon ... 6=Sun
    df = df[df["dow"] < 5].copy()  # business days only
    df["week_index"] = ((df["date"] - pd.Timestamp(start)).dt.days // 7).astype(int)
    df["is_public_holiday"] = df["date"].dt.date.apply(lambda d: d in DE_BE_HOLIDAYS).astype(int)
    # kitchen is closed entirely on public holidays -> no deliveries that day
    df = df[df["is_public_holiday"] == 0].reset_index(drop=True)
    return df


# ----------------------------------------------------------------------
# 2) Synthetic weather (Berlin-like seasonal cycle + noise)
# ----------------------------------------------------------------------
def simulate_weather(dates: pd.Series) -> pd.DataFrame:
    day_of_year = dates.dt.dayofyear
    # Mean annual cycle: coldest ~mid-Jan, hottest ~mid-July
    seasonal = 9.5 + 9.5 * np.sin(2 * np.pi * (day_of_year - 105) / 365.25)
    noise = rng.normal(0, 3.2, size=len(dates))
    temp_mean = seasonal + noise

    # Rain probability higher in autumn/winter, lower in summer
    rain_prob = 0.45 - 0.15 * np.sin(2 * np.pi * (day_of_year - 105) / 365.25)
    rain_draw = rng.random(len(dates))
    precipitation = np.where(rain_draw < rain_prob, rng.gamma(2.0, 3.0, size=len(dates)), 0.0)

    return pd.DataFrame({
        "temp_mean_c": np.round(temp_mean, 1),
        "precipitation_mm": np.round(precipitation, 1),
        "is_hot_day": (temp_mean >= 22).astype(int),
        "is_cold_day": (temp_mean <= 5).astype(int),
        "is_rainy_day": (precipitation > 0.5).astype(int),
    })


# ----------------------------------------------------------------------
# 3) Daily menu selection (rotating menu)
# ----------------------------------------------------------------------
TIER_INCLUSION_PROB = {"core": 0.93, "regular": 0.55, "rotating": 0.32}

def select_daily_menu(day_row, catalog) -> list[dict]:
    week_idx = day_row["week_index"]
    available = [d for d in catalog if d["introduced_week"] <= week_idx]
    menu_today = []
    for dish in available:
        p = TIER_INCLUSION_PROB[dish["tier"]]
        # gentle ramp-up: first 8 weeks after introduction, lower inclusion prob
        weeks_since_intro = week_idx - dish["introduced_week"]
        if weeks_since_intro < 8:
            p = p * (0.4 + 0.6 * weeks_since_intro / 8)
        if rng.random() < p:
            menu_today.append(dish)
    # Safety net: never an empty menu
    if not menu_today:
        menu_today = [rng.choice(available)]
    return menu_today


# ----------------------------------------------------------------------
# 4) Demand model
# ----------------------------------------------------------------------
WEEKDAY_EFFECT = {0: 0.90, 1: 1.05, 2: 1.10, 3: 1.05, 4: 0.85}  # Mon low, Fri low (office attendance pattern)

def demand_multipliers(dish, day_row, weather_row):
    weekday_mult = WEEKDAY_EFFECT[day_row["dow"]]

    # Weather sensitivity: Hot dishes favored when cold/rainy; Cold dishes favored when hot
    if dish["category"] == "Hot":
        weather_mult = 1.0 + 0.35 * weather_row["is_cold_day"] + 0.15 * weather_row["is_rainy_day"] \
                       - 0.25 * weather_row["is_hot_day"]
    else:  # Cold
        weather_mult = 1.0 + 0.30 * weather_row["is_hot_day"] - 0.20 * weather_row["is_cold_day"] \
                       - 0.10 * weather_row["is_rainy_day"]
    weather_mult = max(0.4, weather_mult)

    # Client base growth trend: +20% over 2 years, linear
    trend_mult = 1.0 + 0.20 * (day_row["week_index"] / N_WEEKS)

    # Ramp-up for newly introduced dishes (cold-start)
    weeks_since_intro = day_row["week_index"] - dish["introduced_week"]
    if weeks_since_intro < 8:
        ramp_mult = 0.35 + 0.65 * (weeks_since_intro / 8)
    else:
        ramp_mult = 1.0

    return weekday_mult * weather_mult * trend_mult * ramp_mult


def build_popularity_drift(dish_name: str, n_occurrences: int, rho: float = 0.75, sigma: float = 0.30) -> np.ndarray:
    """
    AR(1) latent 'popularity buzz' per dish across its own occurrence sequence.
    Represents real-world momentum (word-of-mouth, perceived quality drift,
    recurring team-lunch habits) that is NOT explained by weather/calendar alone.
    This is what gives lag/rolling features real predictive signal -- without it,
    a purely exogenous simulator under-states the value of feature engineering
    relative to what was observed on a real-world B2B catering reference dataset.
    """
    local_rng = np.random.default_rng(abs(hash(dish_name)) % (2**32))
    buzz = np.zeros(n_occurrences)
    for t in range(1, n_occurrences):
        buzz[t] = rho * buzz[t - 1] + local_rng.normal(0, sigma)
    return np.exp(buzz)  # multiplicative factor, centered at 1.0


def sample_orders(mean_demand: float) -> int:
    """Negative binomial sampling: more realistic burstiness than Poisson."""
    mean_demand = max(0.5, mean_demand)
    r = 20.0  # dispersion parameter (lower = more overdispersed/bursty)
    p = r / (r + mean_demand)
    val = rng.negative_binomial(r, p)
    return int(val)


# ----------------------------------------------------------------------
# 5) Main generation loop
# ----------------------------------------------------------------------
def generate():
    cal = build_business_days(START_DATE, END_DATE)
    weather = simulate_weather(cal["date"])
    cal = pd.concat([cal.reset_index(drop=True), weather.reset_index(drop=True)], axis=1)

    # --- Pass 1: decide the menu for every day first (needed to know each
    # dish's total occurrence count before building its AR(1) popularity drift) ---
    daily_menus = [select_daily_menu(day_row, DISH_CATALOG) for _, day_row in cal.iterrows()]
    occurrence_counts = {}
    for menu_today in daily_menus:
        for dish in menu_today:
            occurrence_counts[dish["dish"]] = occurrence_counts.get(dish["dish"], 0) + 1

    buzz_by_dish = {
        name: build_popularity_drift(name, n_occ) for name, n_occ in occurrence_counts.items()
    }
    occ_index = {name: 0 for name in occurrence_counts}

    # --- Pass 2: generate quantities, applying each dish's own popularity buzz
    # at its current occurrence index ---
    rows = []
    for (_, day_row), menu_today in zip(cal.iterrows(), daily_menus):
        for dish in menu_today:
            mult = demand_multipliers(dish, day_row, day_row)
            buzz_mult = buzz_by_dish[dish["dish"]][occ_index[dish["dish"]]]
            occ_index[dish["dish"]] += 1
            mean_demand = dish["base_demand"] * mult * buzz_mult
            qty = sample_orders(mean_demand)
            rows.append({
                "date": day_row["date"],
                "dish": dish["dish"],
                "category": dish["category"],
                "tier": dish["tier"],
                "quantity": qty,
                "day_of_week": day_row["date"].day_name(),
                "week_index": day_row["week_index"],
                "temp_mean_c": day_row["temp_mean_c"],
                "precipitation_mm": day_row["precipitation_mm"],
                "is_hot_day": day_row["is_hot_day"],
                "is_cold_day": day_row["is_cold_day"],
                "is_rainy_day": day_row["is_rainy_day"],
            })

    orders = pd.DataFrame(rows).sort_values(["date", "dish"]).reset_index(drop=True)

    # BOM table (long format: dish, ingredient, qty_per_portion)
    bom_rows = []
    for dish in DISH_CATALOG:
        for ingredient, qty in dish["bom"].items():
            bom_rows.append({"dish": dish["dish"], "ingredient": ingredient, "qty_per_portion": qty})
    bom = pd.DataFrame(bom_rows)

    catalog_df = pd.DataFrame([{k: v for k, v in d.items() if k != "bom"} for d in DISH_CATALOG])

    return orders, bom, catalog_df, cal


if __name__ == "__main__":
    orders, bom, catalog_df, cal = generate()
    orders.to_csv("orders.csv", index=False)
    bom.to_csv("bom.csv", index=False)
    catalog_df.to_csv("dish_catalog.csv", index=False)

    print("=== GENERATION SUMMARY ===")
    print(f"Date range: {orders['date'].min().date()} -> {orders['date'].max().date()}")
    print(f"Business days simulated: {cal.shape[0]}")
    print(f"Total order rows (dish-days): {orders.shape[0]}")
    print(f"Total units ordered: {orders['quantity'].sum()}")
    print(f"Dishes: {orders['dish'].nunique()} | Ingredients in BOM: {bom['ingredient'].nunique()}")
    print()
    print("Avg daily orders per dish (top 10 by volume):")
    print(orders.groupby("dish")["quantity"].agg(["mean", "count"]).sort_values("mean", ascending=False).head(10))
    print()
    print("Sample rows:")
    print(orders.head(8))
