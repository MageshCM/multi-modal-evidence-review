import pandas as pd
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.data_loader import DATASET_DIR, BASE_DIR


def evaluate(predicted_path, expected_path):
    pred = pd.read_csv(predicted_path)
    exp = pd.read_csv(expected_path)

    merged = pred.merge(exp, on=["user_id", "image_paths"], suffixes=("_pred", "_exp"))

    if merged.empty:
        print("ERROR: No matching rows after merge. Check that user_id and image_paths align.")
        return

    fields = ["claim_status", "issue_type", "object_part", "severity",
              "evidence_standard_met", "valid_image"]

    print(f"\n{'Field':<30} {'Correct':<10} {'Total':<10} {'Accuracy'}")
    print("-" * 65)

    total_correct = 0
    total = len(merged)

    for field in fields:
        pred_col = field + "_pred"
        exp_col = field + "_exp"
        if pred_col in merged.columns and exp_col in merged.columns:
            correct = (
                merged[pred_col].astype(str).str.lower().str.strip() ==
                merged[exp_col].astype(str).str.lower().str.strip()
            ).sum()
            total_correct += correct
            pct = correct / total * 100 if total else 0
            print(f"{field:<30} {correct:<10} {total:<10} {pct:.1f}%")

    overall = total_correct / (total * len(fields)) * 100 if total else 0
    print(f"\nOverall accuracy: {overall:.1f}%")
    print(f"Rows evaluated:   {total}")
    return overall


if __name__ == "__main__":
    from src.pipeline import run_pipeline

    sample_input  = os.path.join(DATASET_DIR, "sample_claims.csv")
    sample_output = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sample_output.csv")

    print("=" * 60)
    print("STEP 1: Running pipeline on sample_claims.csv ...")
    print("=" * 60)
    run_pipeline(input_csv=sample_input, output_csv=sample_output)

    print("\n" + "=" * 60)
    print("STEP 2: Evaluating against sample_claims.csv labels ...")
    print("=" * 60)
    evaluate(predicted_path=sample_output, expected_path=sample_input)
