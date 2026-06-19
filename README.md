# Multi-Modal Evidence Review System

## Overview

This project implements an automated damage-claim verification system for cars, laptops, and packages.

The system analyzes:

* Claim conversation text
* One or more submitted images
* User claim history
* Evidence requirements

and determines whether the visual evidence:

* Supports the claim
* Contradicts the claim
* Does not provide enough information

Images are treated as the primary source of truth. User conversations define the claimed issue, while user history contributes additional risk context.

---

# Features

The system performs the following tasks:

* Extracts the damage claim from conversation text
* Reviews one or more claim images
* Identifies visible damage types
* Determines affected object parts
* Evaluates evidence sufficiency
* Produces a final claim decision
* Selects supporting image IDs
* Estimates severity
* Detects image quality and fraud indicators
* Incorporates user-history risk signals

Supported objects:

* Car
* Laptop
* Package

---

# Project Structure

code/

├── src/

│   ├── data_loader.py

│   ├── pipeline.py

│   ├── risk_engine.py

│   └── vision_agent.py

│

├── evaluation/

│   ├── evaluator.py

│   ├── sample_output.csv

│   └── evaluation_report.md

│

├── main.py

├── requirements.txt

├── README.md

└── run.bat

dataset/

├── claims.csv

├── sample_claims.csv

├── evidence_requirements.csv

├── user_history.csv

├── output.csv

└── images/

---

# Architecture

The solution consists of four main components.

## 1. Data Loader

Responsible for:

* Loading claim records
* Loading sample claims
* Resolving image paths
* Extracting image IDs
* Detecting repeated users

File:

src/data_loader.py

---

## 2. Vision Agent

The Vision Agent performs image understanding using:

Qwen 2.5 VL 72B Instruct

via OpenRouter.

Responsibilities:

* Analyze submitted images
* Identify damage type
* Identify object part
* Evaluate evidence quality
* Determine claim status
* Estimate severity
* Detect image quality issues

Outputs structured JSON predictions.

File:

src/vision_agent.py

---

## 3. Risk Engine

Combines:

* Vision-based flags
* User-history risk signals

Automatically adds:

* manual_review_required

when triggered by contradiction, manipulation indicators, claim mismatch, or user risk.

File:

src/risk_engine.py

---

## 4. Pipeline

Coordinates the complete workflow.

Steps:

1. Load claims
2. Load images
3. Run vision analysis
4. Generate risk flags
5. Produce structured outputs
6. Save predictions to output.csv

File:

src/pipeline.py

---

# Decision Logic

## Claim Status

supported

Visual evidence clearly matches the claimed damage.

contradicted

The image clearly shows:

* No damage
* Wrong object
* Wrong object part

not_enough_information

The image is insufficient due to:

* Blur
* Obstruction
* Poor angle
* Missing required evidence

---

## Evidence Standard

evidence_standard_met = true

The image set provides enough information to evaluate the claim.

evidence_standard_met = false

The claim cannot be reliably assessed from the provided images.

When evidence_standard_met is false, claim_status is forced to:

not_enough_information

---

## Severity Levels

none

No visible damage.

low

Minor cosmetic damage.

Examples:

* Small scratch
* Minor dent
* Light scuff

medium

Clearly visible damage.

Examples:

* Crack
* Moderate dent
* Torn packaging

high

Severe structural damage.

Examples:

* Major deformation
* Significant crushing
* Broken components

unknown

Severity cannot be determined.

---

# Risk Flags

Possible flags include:

* blurry_image
* cropped_or_obstructed
* low_light_or_glare
* wrong_angle
* wrong_object
* wrong_object_part
* damage_not_visible
* claim_mismatch
* possible_manipulation
* non_original_image
* text_instruction_present
* user_history_risk
* manual_review_required

---

# Running Evaluation

Evaluate the system on sample_claims.csv:

python evaluation/evaluator.py

The evaluator:

1. Runs predictions on sample_claims.csv
2. Generates sample_output.csv
3. Compares predictions against labels
4. Reports accuracy

---

# Generating Final Predictions

Run:

python main.py

This processes:

dataset/claims.csv

and generates:

dataset/output.csv

---

# Output Schema

The system generates the following fields:

* user_id
* image_paths
* user_claim
* claim_object
* evidence_standard_met
* evidence_standard_met_reason
* risk_flags
* issue_type
* object_part
* claim_status
* claim_status_justification
* supporting_image_ids
* valid_image
* severity

---

# Evaluation Results

Evaluation performed on:

dataset/sample_claims.csv

Results:

* Claim Status Accuracy: 70.0%
* Issue Type Accuracy: 70.0%
* Object Part Accuracy: 95.0%
* Severity Accuracy: 65.0%
* Evidence Standard Accuracy: 80.0%
* Valid Image Accuracy: 90.0%

Overall Accuracy:

78.3%

---

# Cost and Runtime Considerations

Model:

Qwen 2.5 VL 72B Instruct

Approximate characteristics:

* Average 1–2 images per claim
* ~3–5 seconds per claim
* Automatic retry handling
* Rate-limit backoff support
* JSON validation and sanitization
* Safe fallback outputs on model failures

The system includes:

* Output validation
* Post-processing rules
* Retry logic
* Rate-limit handling
* Risk-based review escalation

---

# Assumptions

* Images are the primary source of truth.
* User history provides supporting context only.
* Visual evidence overrides conversational claims.
* Claims are evaluated independently.
* Unsupported or missing evidence results in not_enough_information.

---

# Author

Multi-Modal Evidence Review Submission

Built using:

* Python
* OpenRouter
* Qwen 2.5 VL 72B Instruct
* Pandas
* Pillow
