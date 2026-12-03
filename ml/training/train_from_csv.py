"""
Standalone ML training & evaluation script for official AGMARKNET CSV files.
Trains LinearRegression (Ridge), RandomForestRegressor, and XGBoostRegressor
using strictly time-ordered chronological splits and saves evaluation plots.
"""
import argparse
import json
from pathlib import Path
import sys
import matplotlib.pyplot as plt
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR / "backend"))

from app.ml.pipeline import (
    engineer_time_series_features,
    preprocess_price_series,
    train_and_evaluate_models,
)
from app.services.market_data_service import parse_agmarknet_csv_content


def main():
    parser = argparse.ArgumentParser(description="Train ML price prediction models from AGMARKNET CSV.")
    parser.add_argument("--csv", required=True, help="Path to official AGMARKNET CSV file")
    parser.add_argument("--commodity", required=True, help="Commodity name to train on (e.g. Tomato)")
    parser.add_argument("--market", default=None, help="Optional market filter")
    args = parser.parse_args()

    csv_path = Path(args.csv)
    records, failed = parse_agmarknet_csv_content(csv_path.read_text(encoding="utf-8-sig"))
    filtered = [
        {
            "arrival_date": r.arrival_date,
            "modal_price": r.modal_price,
            "arrival_quantity_tonnes": r.arrival_quantity_tonnes or 0.0,
        }
        for r in records
        if r.commodity_name.lower() == args.commodity.lower()
        and (not args.market or r.market_name.lower() == args.market.lower())
    ]

    models_dir = ROOT_DIR / "ml" / "saved_models"
    res = train_and_evaluate_models(
        rows=filtered,
        commodity_name=args.commodity,
        market_name=args.market or "All Markets",
        models_dir=models_dir,
    )

    eval_dir = ROOT_DIR / "ml" / "evaluation"
    eval_dir.mkdir(parents=True, exist_ok=True)
    clean_df, _ = preprocess_price_series(filtered)
    plt.figure(figsize=(10, 4))
    plt.plot(clean_df["arrival_date"], clean_df["modal_price"], color="#1f853f", linewidth=1.8)
    plt.title(f"{args.commodity} Historical Modal Price (INR/quintal)")
    plt.xlabel("Date")
    plt.ylabel("INR / quintal")
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plot_path = eval_dir / f"{args.commodity.lower()}_history.png"
    plt.savefig(plot_path, dpi=150)
    plt.close()

    print(json.dumps(res.__dict__, default=str, indent=2))
    print(f"Saved plot to {plot_path}")


if __name__ == "__main__":
    main()
