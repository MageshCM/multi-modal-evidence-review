import time
import pandas as pd
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.data_loader import load_claims, get_image_paths, get_image_ids, detect_user_risk, BASE_DIR, DATASET_DIR
from src.vision_agent import analyze_claim
from src.risk_engine import build_risk_flags


def run_pipeline(input_csv, output_csv):
    print(f"  Loading: {input_csv}")
    df = load_claims(input_csv)
    risk_users = detect_user_risk(df)

    # Cross-check user_ids with sample_claims too
    try:
        sample_path = os.path.join(DATASET_DIR, "sample_claims.csv")
        sample_df = load_claims(sample_path)
        risk_users.update(detect_user_risk(sample_df))
        overlap = set(df["user_id"]) & set(sample_df["user_id"])
        risk_users.update(overlap)
    except Exception as e:
        print(f"  Note: could not cross-check sample_claims.csv: {e}")

    results = []

    for i, row in df.iterrows():
        print(f"Processing {i + 1}/{len(df)}: {row['user_id']} — {row['claim_object']}")

        image_paths = get_image_paths(row)   # resolved from BASE_DIR
        image_ids = get_image_ids(row)
        is_user_risk = row["user_id"] in risk_users

        vision = analyze_claim(
            image_paths=image_paths,
            user_claim=row["user_claim"],
            claim_object=row["claim_object"],
            image_ids=image_ids,
            user_risk=is_user_risk
        )

        # Enforce: evidence_standard_met=false → not_enough_information
        if not vision.get("evidence_standard_met", True):
            vision["claim_status"] = "not_enough_information"

        risk_flags = build_risk_flags(vision, is_user_risk)

        supporting = vision.get("supporting_image_ids", [])
        supporting_str = ";".join(supporting) if supporting else "none"

        results.append({
            "user_id": row["user_id"],
            "image_paths": row["image_paths"],
            "user_claim": row["user_claim"],
            "claim_object": row["claim_object"],
            "evidence_standard_met": str(vision["evidence_standard_met"]).lower(),
            "evidence_standard_met_reason": vision["evidence_standard_met_reason"],
            "risk_flags": risk_flags,
            "issue_type": vision["issue_type"],
            "object_part": vision["object_part"],
            "claim_status": vision["claim_status"],
            "claim_status_justification": vision["claim_status_justification"],
            "supporting_image_ids": supporting_str,
            "valid_image": str(vision["valid_image"]).lower(),
            "severity": vision["severity"]
        })

        if i < len(df) - 1:
            time.sleep(4)

    out_df = pd.DataFrame(results)
    out_df.to_csv(output_csv, index=False)
    print(f"\nSaved {len(results)} rows to {output_csv}")


if __name__ == "__main__":
    output_path = os.path.join(BASE_DIR, "dataset", "output.csv")
    run_pipeline(
        input_csv=os.path.join(DATASET_DIR, "claims.csv"),
        output_csv=output_path
    )
