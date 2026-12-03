from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from sklearn.model_selection import TimeSeriesSplit
from xgboost import XGBRegressor

FEATURE_COLUMNS = [
    "lag_1",
    "lag_7",
    "lag_30",
    "rolling_mean_7",
    "rolling_std_7",
    "rolling_mean_30",
    "day_of_year_sin",
    "day_of_year_cos",
    "month",
    "day_of_week",
    "arrival_lag_1",
]

MIN_ROWS_FOR_7D = 45
MIN_ROWS_FOR_30D = 120


@dataclass
class TrainingResult:
    commodity_name: str
    market_name: str
    best_model_name: str
    version_tag: str
    artifact_path: str
    mae: float
    rmse: float
    mape: float
    smape: float
    all_model_metrics: Dict[str, Dict[str, float]]
    training_rows: int
    validation_rows: int
    train_start_date: date
    train_end_date: date
    last_actual_date: date
    last_actual_price: float
    outlier_count: int


def compute_mape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    mask = y_true != 0
    if not np.any(mask):
        return 0.0
    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100.0)


def compute_smape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    denom = np.abs(y_true) + np.abs(y_pred)
    mask = denom != 0
    if not np.any(mask):
        return 0.0
    return float(np.mean(2.0 * np.abs(y_true[mask] - y_pred[mask]) / denom[mask]) * 100.0)


def preprocess_price_series(rows: List[Dict[str, Any]]) -> Tuple[pd.DataFrame, int]:
    """
    Clean, deduplicate, reindex to daily time-ordered series, and flag abnormal price spikes.
    Strictly causal: missing days are forward-filled from prior observations only.
    """
    df = pd.DataFrame(rows)
    df["arrival_date"] = pd.to_datetime(df["arrival_date"])
    df = df.sort_values("arrival_date")

    # Deduplicate same-date records by taking mean modal price and sum of arrivals
    agg_dict: Dict[str, Any] = {"modal_price": "mean"}
    if "arrival_quantity_tonnes" in df.columns:
        agg_dict["arrival_quantity_tonnes"] = "sum"
    df = df.groupby("arrival_date", as_index=False).agg(agg_dict)

    # Identify statistical outliers (IQR rule) for reporting without fabricating data
    q1 = df["modal_price"].quantile(0.25)
    q3 = df["modal_price"].quantile(0.75)
    iqr = q3 - q1
    outlier_count = 0
    if iqr > 0:
        lower_fence = q1 - 2.5 * iqr
        upper_fence = q3 + 2.5 * iqr
        outlier_count = int(((df["modal_price"] < lower_fence) | (df["modal_price"] > upper_fence)).sum())

    # Reindex to continuous daily frequency and forward-fill gaps causally
    full_idx = pd.date_range(df["arrival_date"].min(), df["arrival_date"].max(), freq="D")
    df = df.set_index("arrival_date").reindex(full_idx)
    df.index.name = "arrival_date"
    df["modal_price"] = df["modal_price"].ffill()
    if "arrival_quantity_tonnes" in df.columns:
        df["arrival_quantity_tonnes"] = df["arrival_quantity_tonnes"].fillna(
            df["arrival_quantity_tonnes"].median() if df["arrival_quantity_tonnes"].notna().any() else 0.0
        )
    else:
        df["arrival_quantity_tonnes"] = 0.0
    df = df.reset_index()
    return df, outlier_count


def engineer_time_series_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create strictly causal lag, rolling, seasonal, and arrival features."""
    feat = df.copy()
    feat["lag_1"] = feat["modal_price"].shift(1)
    feat["lag_7"] = feat["modal_price"].shift(7)
    feat["lag_30"] = feat["modal_price"].shift(30)
    feat["rolling_mean_7"] = feat["modal_price"].shift(1).rolling(window=7, min_periods=1).mean()
    feat["rolling_std_7"] = feat["modal_price"].shift(1).rolling(window=7, min_periods=1).std().fillna(0.0)
    feat["rolling_mean_30"] = feat["modal_price"].shift(1).rolling(window=30, min_periods=1).mean()

    doy = feat["arrival_date"].dt.dayofyear
    feat["day_of_year_sin"] = np.sin(2.0 * np.pi * doy / 365.25)
    feat["day_of_year_cos"] = np.cos(2.0 * np.pi * doy / 365.25)
    feat["month"] = feat["arrival_date"].dt.month
    feat["day_of_week"] = feat["arrival_date"].dt.dayofweek
    feat["arrival_lag_1"] = feat["arrival_quantity_tonnes"].shift(1).fillna(0.0)

    feat = feat.dropna(subset=["lag_1", "lag_7", "lag_30"]).reset_index(drop=True)
    return feat


def train_and_evaluate_models(
    rows: List[Dict[str, Any]],
    commodity_name: str,
    market_name: str,
    models_dir: Path,
) -> TrainingResult:
    if len(rows) < MIN_ROWS_FOR_7D:
        raise ValueError(
            f"Insufficient historical records for {commodity_name} ({market_name}). "
            f"Found {len(rows)} records; at least {MIN_ROWS_FOR_7D} daily records are required."
        )

    clean_df, outlier_count = preprocess_price_series(rows)
    feat_df = engineer_time_series_features(clean_df)
    if len(feat_df) < 15:
        raise ValueError(
            f"Insufficient time-series rows after 30-day lag window ({len(feat_df)} rows available; need >= 15)."
        )

    # Chronological 80/20 split (no random shuffling -> zero future data leakage)
    split_idx = max(10, int(len(feat_df) * 0.8))
    if split_idx >= len(feat_df):
        split_idx = len(feat_df) - 3

    train_df = feat_df.iloc[:split_idx]
    val_df = feat_df.iloc[split_idx:]

    X_train = train_df[FEATURE_COLUMNS].to_numpy()
    y_train = train_df["modal_price"].to_numpy()
    X_val = val_df[FEATURE_COLUMNS].to_numpy()
    y_val = val_df["modal_price"].to_numpy()

    candidates = {
        "LinearRegression": Ridge(alpha=1.0),
        "RandomForestRegressor": RandomForestRegressor(
            n_estimators=150, max_depth=8, min_samples_leaf=2, random_state=42, n_jobs=1
        ),
        "XGBoostRegressor": XGBRegressor(
            n_estimators=150,
            max_depth=4,
            learning_rate=0.05,
            subsample=0.85,
            colsample_bytree=0.85,
            random_state=42,
            n_jobs=1,
        ),
    }

    metrics_by_model: Dict[str, Dict[str, float]] = {}
    best_name = None
    best_rmse = float("inf")

    for name, model in candidates.items():
        # Walk-forward time-series cross-validation on chronological training segment
        wf_rmses: List[float] = []
        if len(X_train) >= 24:
            tscv = TimeSeriesSplit(n_splits=3)
            for tr_idx, va_idx in tscv.split(X_train):
                model.fit(X_train[tr_idx], y_train[tr_idx])
                wf_pred = np.maximum(0.0, model.predict(X_train[va_idx]))
                wf_rmses.append(float(root_mean_squared_error(y_train[va_idx], wf_pred)))

        model.fit(X_train, y_train)
        preds = np.maximum(0.0, model.predict(X_val))
        mae = float(mean_absolute_error(y_val, preds))
        rmse = float(root_mean_squared_error(y_val, preds))
        mape = compute_mape(y_val, preds)
        smape = compute_smape(y_val, preds)
        metrics_by_model[name] = {
            "mae": round(mae, 2),
            "rmse": round(rmse, 2),
            "mape": round(mape, 2),
            "smape": round(smape, 2),
            "walk_forward_rmse": round(float(np.mean(wf_rmses)), 2) if wf_rmses else round(rmse, 2),
        }
        if rmse < best_rmse:
            best_rmse = rmse
            best_name = name

    assert best_name is not None
    # Refit winning architecture on full chronological history for forward forecasting
    final_model = candidates[best_name]
    X_full = feat_df[FEATURE_COLUMNS].to_numpy()
    y_full = feat_df["modal_price"].to_numpy()
    final_model.fit(X_full, y_full)

    models_dir.mkdir(parents=True, exist_ok=True)
    safe_slug = "".join(c if c.isalnum() else "_" for c in f"{commodity_name}_{market_name}".lower()).strip("_")
    version_tag = f"v{date.today().strftime('%Y%m%d')}_{best_name.lower()}"
    artifact_file = models_dir / f"{safe_slug}_{version_tag}.joblib"

    joblib.dump(
        {
            "model": final_model,
            "model_name": best_name,
            "feature_columns": FEATURE_COLUMNS,
            "commodity_name": commodity_name,
            "market_name": market_name,
            "metrics": metrics_by_model[best_name],
            "all_model_metrics": metrics_by_model,
            "history_tail": clean_df.tail(35).to_dict(orient="records"),
        },
        artifact_file,
    )

    best_metrics = metrics_by_model[best_name]
    return TrainingResult(
        commodity_name=commodity_name,
        market_name=market_name,
        best_model_name=best_name,
        version_tag=version_tag,
        artifact_path=str(artifact_file),
        mae=best_metrics["mae"],
        rmse=best_metrics["rmse"],
        mape=best_metrics["mape"],
        smape=best_metrics["smape"],
        all_model_metrics=metrics_by_model,
        training_rows=len(train_df),
        validation_rows=len(val_df),
        train_start_date=train_df["arrival_date"].min().date(),
        train_end_date=val_df["arrival_date"].max().date(),
        last_actual_date=clean_df["arrival_date"].max().date(),
        last_actual_price=round(float(clean_df["modal_price"].iloc[-1]), 2),
        outlier_count=outlier_count,
    )


def generate_recursive_forecast(
    artifact_path: str,
    recent_rows: List[Dict[str, Any]],
    horizon_days: int = 7,
    anchor_date: Optional[date] = None,
) -> List[Dict[str, Any]]:
    """
    Generate time-ordered recursive multi-step price predictions relative to anchor_date (current date).
    Confidence bands widen with sqrt(step) * validation RMSE.
    """
    bundle = joblib.load(artifact_path)
    model = bundle["model"]
    rmse = float(bundle["metrics"].get("rmse") or 100.0)

    clean_df, _ = preprocess_price_series(recent_rows)
    prices: List[float] = [float(p) for p in clean_df["modal_price"].tolist()]
    arrivals: List[float] = [float(a) for a in clean_df["arrival_quantity_tonnes"].tolist()]
    last_date: date = clean_df["arrival_date"].max().date()
    median_arrival = float(np.median(arrivals)) if arrivals else 0.0

    effective_anchor = anchor_date if (anchor_date is not None and anchor_date > last_date) else last_date
    gap_days = max(0, (effective_anchor - last_date).days)
    total_steps = gap_days + horizon_days

    forecasts: List[Dict[str, Any]] = []
    for step in range(1, total_steps + 1):
        target_d = last_date + timedelta(days=step)
        lag_1 = prices[-1]
        lag_7 = prices[-7] if len(prices) >= 7 else prices[0]
        lag_30 = prices[-30] if len(prices) >= 30 else prices[0]
        window_7 = prices[-7:]
        window_30 = prices[-30:]
        rolling_mean_7 = float(np.mean(window_7))
        rolling_std_7 = float(np.std(window_7, ddof=1)) if len(window_7) > 1 else 0.0
        rolling_mean_30 = float(np.mean(window_30))

        doy = target_d.timetuple().tm_yday
        row_vec = np.array(
            [
                [
                    lag_1,
                    lag_7,
                    lag_30,
                    rolling_mean_7,
                    rolling_std_7,
                    rolling_mean_30,
                    np.sin(2.0 * np.pi * doy / 365.25),
                    np.cos(2.0 * np.pi * doy / 365.25),
                    float(target_d.month),
                    float(target_d.weekday()),
                    arrivals[-1] if arrivals else median_arrival,
                ]
            ]
        )
        pred = max(50.0, float(model.predict(row_vec)[0]))
        if step > gap_days:
            rel_horizon = step - gap_days
            band = 1.28 * rmse * np.sqrt(step / 3.0)
            forecasts.append(
                {
                    "target_date": target_d,
                    "horizon_days": rel_horizon,
                    "predicted_price": round(pred, 2),
                    "lower_bound": round(max(10.0, pred - band), 2),
                    "upper_bound": round(pred + band, 2),
                }
            )
        prices.append(pred)
        arrivals.append(median_arrival)

    return forecasts
