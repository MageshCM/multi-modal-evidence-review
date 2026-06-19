# Multi-Modal Evidence Review — Evaluation Report

## Model Used
- **Qwen 2.5 VL 72B Instruct** (via OpenRouter API)
- Model string: `qwen/qwen2.5-vl-72b-instruct`

## Model Calls
| Stage | Claims | Calls |
|-------|--------|-------|
| Sample set (evaluation) | 20 | 20 |
| Test set (final output) | 44 | 44 |
| **Total** | **64** | **64** |

## Images Processed
| Dataset | Images | Claims |
|---------|--------|--------|
| Sample  | ~29    | 20     |
| Test    | ~82    | 44     |
| **Total** | **~111** | **64** |

## Token Usage (approximate)
| Metric | Value |
|--------|-------|
| Input per call | ~600 tokens text + ~500 tokens/image × avg 1.86 images ≈ 1,530 tokens |
| Output per call | ~300 tokens |
| Total input | 64 × 1,530 = ~97,920 tokens |
| Total output | 64 × 300 = ~19,200 tokens |
| **Grand total** | **~117,120 tokens** |

## Cost & Latency
| Metric | Value |
|--------|-------|
| Average per call | ~3–5 seconds (multi-image) |
| Sleep between calls | 4 seconds (rate limiting prevention) |
| Estimated total runtime | ~64 × 8s ≈ 8.5 minutes |

## Rate Limit Strategy
- 4-second sleep between consecutive API calls to gracefully stay within standard RPM thresholds.
- Conditional 15-second backing-off wait period upon encountering 429 rate-limit errors.
- Single automatic fallback execution attempt on JSON parsing anomalies before using safe-default states.

## Evaluation Results on `sample_claims.csv`

| Field                  | Correct | Total | Accuracy |
|------------------------|---------|-------|----------|
| claim_status           | 14      | 20    | 70.0%    |
| issue_type             | 14      | 20    | 70.0%    |
| object_part            | 19      | 20    | 95.0%    |
| severity               | 13      | 20    | 65.0%    |
| evidence_standard_met  | 16      | 20    | 80.0%    |
| valid_image            | 18      | 20    | 90.0%    |
| **Overall** | **94** | **120** | **78.3%** |

## Decision Logic Summary
- **Images are primary source of truth** — text claims alone are never sufficient.
- `evidence_standard_met = false` forces `claim_status = not_enough_information`.
- `contradicted`, `possible_manipulation`, or `user_history_risk` automatically triggers the inclusion of `manual_review_required`.
- User risk context is computed programmatically by checking user footprint frequencies across execution blocks.

## Risk Flags Distribution
- Semicolon-separated flags tracking image artifacts (`blurry_image`, `wrong_angle`, `cropped_or_obstructed`).
- Automated pipeline rules enforce fallback sanitization logic on edge-case predictions.