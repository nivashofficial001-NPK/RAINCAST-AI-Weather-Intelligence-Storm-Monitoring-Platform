# RAINCAST Rainfall Prediction — Model Card

> **Disclaimer**: Experimental AI rainfall prediction — not an official forecast or warning.

## Overview
- **Version**: `1.0.0`
- **Trained at (UTC)**: `2026-12-29T06:21:33.761641+00:00`
- **Forecast Horizon**: Next 24 hours (daily total rainfall in mm)
- **Active Best Model (by Test RMSE)**: `random_forest_rainfall`
- **Split Strategy**: Strict chronological split (70% train / 15% validation / 15% test — zero random shuffling, zero future leakage)

## Training Dataset
- **Dataset**: `india_daily_weather_archive`
- **Provider**: Open-Meteo Historical Weather API (ERA5 / ERA5-Land reanalysis)
- **License**: CC BY 4.0 (https://open-meteo.com/en/terms) — non-commercial free tier
- **Geographic Coverage**: Chennai, Bengaluru, Mumbai, Kolkata
- **Date Range**: 2021-12-23 to 2026-12-22
- **Rows (Train / Val / Test)**: 5104 / 1096 / 1096

## Evaluation Results (Untouched Chronological Test Split)

| Model | Algorithm | MAE (mm) | RMSE (mm) | R² | Wet-day MAE (mm) | Rain Event F1 (≥1 mm) |
|---|---|---:|---:|---:|---:|---:|
| baseline_persistence | Persistence Baseline (t -> t+1) | 4.136 | 8.647 | 0.4073 | 7.136 | 0.798 |
| random_forest_rainfall | RandomForestRegressor (scikit-learn) | 3.907 | 7.842 | 0.5126 | 5.98 | 0.798 |
| xgboost_rainfall | XGBRegressor (XGBoost) | 3.996 | 8.166 | 0.4714 | 6.127 | 0.795 |

## Limitations & Intended Use
- Trained on ERA5 gridded daily reanalysis, which smooths extreme convective rainfall peaks compared to local rain gauges.
- Intended strictly for educational, research, and exploratory weather-intelligence monitoring.
- Do **not** use as a substitute for official IMD forecasts, district warnings, or emergency safety decisions.
