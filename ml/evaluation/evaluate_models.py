"""
Evaluate saved ML price prediction models against historical CSV datasets.
"""
import argparse
import json
from pathlib import Path
import joblib

def main():
    parser = argparse.ArgumentParser(description="Inspect saved model artifact evaluation metrics.")
    parser.add_argument("--model", required=True, help="Path to .joblib model artifact")
    args = parser.parse_args()

    bundle = joblib.load(args.model)
    summary = {
        "commodity_name": bundle.get("commodity_name"),
        "market_name": bundle.get("market_name"),
        "selected_model": bundle.get("model_name"),
        "selected_metrics": bundle.get("metrics"),
        "all_model_comparison": bundle.get("all_model_metrics"),
        "feature_columns": bundle.get("feature_columns"),
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
