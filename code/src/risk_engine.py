def build_risk_flags(vision_output, is_user_risk):
    """
    Combine image quality flags from the vision model with user-history risk
    and auto-add manual_review_required where required by the decision rules.
    """
    flags = list(vision_output.get("image_quality_flags", []))

    # Add user history risk if user appears multiple times across datasets
    if is_user_risk:
        if "user_history_risk" not in flags:
            flags.append("user_history_risk")

    # Auto-add manual_review_required triggers
    triggers = ["user_history_risk", "possible_manipulation", "claim_mismatch"]
    if vision_output.get("claim_status") == "contradicted":
        if "manual_review_required" not in flags:
            flags.append("manual_review_required")
    if any(t in flags for t in triggers):
        if "manual_review_required" not in flags:
            flags.append("manual_review_required")

    # Deduplicate while preserving order
    seen = []
    for f in flags:
        if f not in seen:
            seen.append(f)

    return ";".join(seen) if seen else "none"
