import json
import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from ml_models.ensemble_pipeline import train_ensemble


def main():
    artifacts = train_ensemble()
    report_path = os.path.join(os.path.dirname(__file__), "ensemble_artifacts", "metadata.json")

    print("Ensemble training complete.")
    print(f"Best classifier: {artifacts.best_classifier_name}")
    print(f"Best anomaly model: {artifacts.best_anomaly_name}")
    print("\nClassification and anomaly benchmarks were saved to:")
    print(report_path)

    print("\nSummary:")
    print(json.dumps(artifacts.report, indent=2)[:6000])


if __name__ == "__main__":
    main()
