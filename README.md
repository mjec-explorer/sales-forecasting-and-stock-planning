````markdown
# Data-Driven Daily Sales Forecasting and Demand-Based Stock Planning for Food Service Operations

This repository contains the implementation for an MSc thesis project on daily dish-level sales forecasting and demand-based stock planning for food service operations with rotating weekly menus.

The project investigates whether occurrence-based feature engineering can improve demand forecasting for intermittently appearing dishes, and whether dish-level forecasts can be translated into ingredient-level purchase quantities through a Bill-of-Materials mapping.

## Project overview

Corporate catering and food service operators often need to plan ingredient purchases before actual demand is known. This becomes more difficult when menus rotate weekly, because individual dishes do not appear on a fixed daily schedule. As a result, historical demand for each dish is irregular and conventional calendar-based lag features may be missing or misleading.

This project proposes a two-stage pipeline:

1. Forecast daily dish-level demand under rotating-menu conditions.
2. Convert dish-level forecasts into weekly ingredient-level purchase plans using a Bill-of-Materials mapping.

The pipeline is evaluated using forecasting metrics and downstream stock-planning outcomes.

## Dataset note

The repository uses a synthetic dataset generated to emulate realistic B2B corporate catering demand patterns.

The synthetic design includes:

- business-day operations for one simulated kitchen,
- a rotating menu structure,
- core, regular, and rotating dishes,
- weather and holiday effects,
- client growth trend,
- dish-level popularity drift,
- cold-start dishes introduced during the timeline,
- recipe-level ingredient mappings through a Bill-of-Materials.

The synthetic dataset is used to make the project reproducible and shareable without exposing proprietary operational data or company-specific information.

## What the notebook does

The main notebook runs the full pipeline from data generation to stock-planning evaluation.

### 1. Dish catalog and Bill-of-Materials

Defines a dish catalog with core, regular, and rotating dishes. Each dish is mapped to required ingredients and quantity-per-portion values through a Bill-of-Materials structure.

### 2. Synthetic data generation

Generates business-day dish-level demand data with rotating menus, weather sensitivity, public holiday effects, client growth, cold-start dishes, and per-dish popularity drift.

### 3. Feature engineering

Compares two feature sets:

- baseline calendar-and-weather features,
- engineered occurrence-based lag and rolling features.

Occurrence-based features are calculated over each dish's own sequence of menu appearances, rather than fixed calendar offsets.

### 4. Model comparison

Trains and compares:

- Ridge regression,
- LightGBM,
- CatBoost.

Models are evaluated using a strict time-based train-validation split.

### 5. Stock-planning evaluation

Converts dish-level forecasts into weekly ingredient purchase quantities using the Bill-of-Materials mapping.

The following ordering strategies are compared:

- naive last-week-usage baseline,
- forecast-based planning,
- forecast-based planning with 10% safety stock.

## Evaluation metrics

Forecasting accuracy is evaluated using:

- WAPE: Weighted Absolute Percentage Error,
- MAE: Mean Absolute Error,
- RMSE: Root Mean Squared Error.

Stock-planning performance is evaluated using:

- ingredient overbuy,
- ingredient shortfall.

## Repository structure

```text
notebooks/
  Sales_Forecasting_Stock_Planning.ipynb   # main notebook

src/
  catalog.py                               # dish catalog and Bill-of-Materials
  generate_dataset.py                      # synthetic data generation
  feature_engineering.py                   # baseline and engineered features
  train_compare.py                         # model training and comparison
  stock_planning.py                        # stock-planning evaluation

requirements.txt
README.md
````

## Running the project

Create and activate a virtual environment, then install the required packages:

```bash
pip install -r requirements.txt
```

Open the notebook:

```bash
jupyter notebook notebooks/Sales_Forecasting_Stock_Planning.ipynb
```

Run all cells from top to bottom.

No external credentials, private API access, or network connection are required. The dataset and weather-related variables are generated synthetically.

## Headline results

The reported thesis run shows that occurrence-based feature engineering improves WAPE across all evaluated models.

| Model            | Baseline WAPE | Engineered WAPE | WAPE reduction |
| ---------------- | ------------: | --------------: | -------------: |
| CatBoost         |         0.436 |           0.363 |          16.7% |
| LightGBM         |         0.470 |           0.383 |          18.5% |
| Ridge regression |         0.464 |           0.380 |          18.1% |

After feature engineering, CatBoost achieves the lowest WAPE in the reported validation run, although the difference between CatBoost, Ridge regression, and LightGBM is small.

The stock-planning evaluation shows that forecast-based planning improves ingredient-level purchasing outcomes compared with the naive last-week-usage baseline.

| Strategy                    | Overbuy change | Shortfall change |
| --------------------------- | -------------: | ---------------: |
| Naive last-week usage       |       Baseline |         Baseline |
| Forecast-based              |         -80.6% |           -16.1% |
| Forecast + 10% safety stock |         -65.0% |           -44.5% |

These results should be interpreted as evidence of relative pipeline behavior on a synthetic dataset, not as production performance guarantees for a real kitchen.

## Research contribution

The project makes three main contributions:

1. It applies occurrence-based feature engineering to rotating-menu demand forecasting.
2. It compares Ridge regression, LightGBM, and CatBoost under the same validation design.
3. It links dish-level forecasts to ingredient-level stock planning through a Bill-of-Materials mapping.

The key idea is that forecasting should not stop at predicted dish quantities. For food service operations, forecasts become more useful when they are connected to procurement decisions.

## Limitations

This project uses synthetic data rather than live operational data. Although the data generation process is designed to reflect realistic food service demand patterns, it cannot fully capture all factors in a real kitchen environment, such as supplier constraints, ingredient substitutions, storage limits, client-specific behavior, or last-minute operational decisions.

The safety-stock strategy uses a fixed 10% buffer and should be treated as a simple benchmark rather than an optimized inventory policy.

## Future work

Future extensions could include:

* validation on real operational data,
* ingredient cost and shelf-life constraints,
* supplier lead times,
* storage capacity limits,
* probabilistic or quantile-based forecasts,
* ingredient-specific safety-stock policies,
* a decision-support dashboard for kitchen planning.

## Status

```markdown
This repository contains the implementation for my Masters Thesis Project on Daily dish-level Sales Forecasting and Demand-based Stock Planning for food service operations with rotating weekly menus.
```


```
```
