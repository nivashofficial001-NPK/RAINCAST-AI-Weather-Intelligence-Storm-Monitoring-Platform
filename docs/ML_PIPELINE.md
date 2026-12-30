# RAINCAST — Machine Learning & Anomaly Detection Pipeline

## 1. Rainfall Prediction Pipeline (`ml/`)

- **Problem Formulation**: Predict next-24h total daily rainfall (`precipitation_sum` on day `t+1`, in mm) using strictly causal features observed at or before day `t`.
- **Dataset**: Permitted Open-Meteo Historical Weather API (ERA5 / ERA5-Land daily reanalysis, **CC BY 4.0**) for Chennai, Bengaluru, Mumbai, and Kolkata (5-year rolling window).
- **No Leakage Design**:
  1. Strict chronological split by date: **70% train / 15% validation / 15% test** (zero random shuffling).
  2. Imputation medians computed **strictly on the training split**.
  3. Rolling windows (`rain_roll_3d`, `rain_roll_7d`) and lags (`rain_lag_1d`, `rain_lag_2d`, `pressure_diff_1d`) look strictly backward in time.
  4. Automated leakage test in `backend/tests/test_ml_leakage.py`.
- **Models Evaluated**:
  1. `baseline_persistence` — Predicts tomorrow's rainfall equals today's (`rain_lag_1d`).
  2. `random_forest_rainfall` — `RandomForestRegressor` (CPU, `n_estimators=200`, `max_depth=12`).
  3. `xgboost_rainfall` — `XGBRegressor` (CPU, optional if package installed).
- **Evaluation Metrics**: MAE (mm), RMSE (mm), R², Bias (mm), Wet-day MAE (`>= 1.0 mm`), Rain-event Precision / Recall / F1 (`>= 1.0 mm`).
- **Uncertainty Band**: Approximate 80% normal residual interval (`±1.28 × validation residual std`), clearly disclosed in every API response and UI panel.

### Running the Pipeline
```powershell
cd d:\raincast
.\backend\.venv\Scripts\python.exe ml\preprocessing\fetch_dataset.py
.\backend\.venv\Scripts\python.exe ml\training\train_models.py
```

Outputs:
- `ml/datasets/india_daily_weather_archive.csv` + `.metadata.json`
- `ml/models/*.joblib`
- `ml/reports/evaluation_report.json`
- `ml/reports/model_card.md`

## 2. Anomaly Detection Engine (`backend/app/ml/anomaly.py`)

Combines three complementary methods on `temperature`, `wind_speed`, `pressure`, and `precipitation`:
1. **Rolling-Window Z-Score** (strictly prior 24-point window, flags `|z| >= 3.0`).
2. **Physical Threshold Validation** (e.g., IMD heavy rainfall reference `>= 64.5 mm`, winds `> 62 km/h`, pressure `< 995 hPa`).
3. **Isolation Forest** (multivariate outlier detection across all 4 metrics when `>= 24` complete points are available).

All outputs are labeled **"Unusual weather pattern (data anomaly)"** and explicitly disclaim that anomaly detection does **not** predict cyclone formation.
