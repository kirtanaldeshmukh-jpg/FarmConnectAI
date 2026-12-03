"""
Reusable data preprocessing and causal feature engineering CLI for AGMARKNET CSV datasets.
"""
import argparse
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR / "backend"))

from app.ml.pipeline import engineer_time_series_features, preprocess_price_series
from app.services.market_data_service import parse_agmarknet_csv_content


def main():
    parser = argparse.ArgumentParser(description="Preprocess official AGMARKNET CSV into ML features.")
    parser.add_argument("--csv", required=True, help="Input CSV file path")
    parser.add_argument("--commodity", required=True, help="Commodity filter")
    parser.add_argument("--out", required=True, help="Output processed CSV path")
    args = parser.parse_args()

    records, failed = parse_agmarknet_csv_content(Path(args.csv).read_text(encoding="utf-8-sig"))
    rows = [
        {
            "arrival_date": r.arrival_date,
            "modal_price": r.modal_price,
            "arrival_quantity_tonnes": r.arrival_quantity_tonnes or 0.0,
        }
        for r in records
        if r.commodity_name.lower() == args.commodity.lower()
    ]
    clean_df, outliers = preprocess_price_series(rows)
    feat_df = engineer_time_series_features(clean_df)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    feat_df.to_csv(args.out, index=False)
    print(f"Processed {len(feat_df)} feature rows ({outliers} IQR outliers flagged, {failed} malformed rows skipped).")


if __name__ == "__main__":
    main()
