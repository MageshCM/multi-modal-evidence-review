from openai import OpenAI
import base64
import io
import json
import os
import time
import PIL.Image
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY")
)

MODEL = "qwen/qwen2.5-vl-72b-instruct"
MAX_IMAGE_DIM = 1024

SAFE_DEFAULT = {
    "evidence_standard_met": False,
    "evidence_standard_met_reason": "Could not parse model response",
    "issue_type": "unknown",
    "object_part": "unknown",
    "claim_status": "not_enough_information",
    "claim_status_justification": "Model response could not be parsed.",
    "supporting_image_ids": [],
    "valid_image": False,
    "severity": "unknown",
    "image_quality_flags": []
}

ALLOWED_CLAIM_STATUS = {"supported", "contradicted", "not_enough_information"}
ALLOWED_ISSUE_TYPE   = {"dent","scratch","crack","glass_shatter","broken_part","missing_part",
                        "torn_packaging","crushed_packaging","water_damage","stain","none","unknown"}
ALLOWED_OBJECT_PART  = {"front_bumper","rear_bumper","door","hood","windshield","side_mirror",
                        "headlight","taillight","fender","quarter_panel",
                        "screen","keyboard","trackpad","hinge","lid","corner","port","base",
                        "box","package_corner","package_side","seal","label","contents","item",
                        "body","unknown"}
ALLOWED_SEVERITY     = {"none","low","medium","high","unknown"}
ALLOWED_RISK_FLAGS   = {"blurry_image","cropped_or_obstructed","low_light_or_glare","wrong_angle",
                        "wrong_object","wrong_object_part","damage_not_visible","claim_mismatch",
                        "possible_manipulation","non_original_image","text_instruction_present",
                        "user_history_risk","manual_review_required"}

FEW_SHOTS = """
EXAMPLE A — contradicted: wrong object in image
Claim: shipping box arrived badly crushed.
Image: shows a food can, not a box.
→ claim_status=contradicted, evidence_standard_met=true, issue_type=unknown,
  object_part=unknown, severity=low, valid_image=true,
  flags=[wrong_object, claim_mismatch, manual_review_required]
Rule: Clear image of WRONG object = contradicted. issue_type=unknown (can't assess claimed damage).

EXAMPLE B — contradicted: part visible, no damage present
Claim: laptop trackpad has physical damage. Image has annotation circles drawn on it.
Image: trackpad fully visible, well-lit. No actual scratch/crack/dent visible — only circles.
→ claim_status=contradicted, evidence_standard_met=true, issue_type=none,
  object_part=trackpad, severity=none, valid_image=true,
  flags=[damage_not_visible, text_instruction_present, manual_review_required]
Rule: Annotation circles/arrows are NOT damage. If area shows no real damage → issue_type=none, severity=none.

EXAMPLE C — not_enough_information: contents claim, interior not shown
Claim: item ordered was not inside the box.
Image: box exterior, or box with packing material only — item NOT visible.
→ claim_status=not_enough_information, evidence_standard_met=false, issue_type=unknown,
  object_part=contents, severity=unknown, valid_image=false
Rule: Missing-item claims need opened box interior clearly visible. Otherwise evidence_standard_met=false, valid_image=false.
""".strip()


def image_to_base64(path):
    with PIL.Image.open(path) as img:
        img = img.convert("RGB")
        if max(img.size) > MAX_IMAGE_DIM:
            img.thumbnail((MAX_IMAGE_DIM, MAX_IMAGE_DIM), PIL.Image.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=88)
        return base64.b64encode(buf.getvalue()).decode("utf-8")


def build_prompt(user_claim, claim_object, image_ids, user_risk_flag, retry=False):
    retry_note = "\nIMPORTANT: Last response was not valid JSON. Reply ONLY with raw JSON, no markdown.\n" if retry else ""
    return f"""You are an insurance damage claim verifier.{retry_note}

CALIBRATION EXAMPLES
{FEW_SHOTS}

CRITICAL DISTINCTIONS:
- crack: glass/screen cracked but in one piece (windshield crack, laptop screen crack line)
- glass_shatter: glass fully fragmented/shattered into pieces (rare for screens)
- broken_part: component detached, snapped off, or housing broken (mirror arm, trim piece)
- stain: dry residue/discoloration left on surface AFTER liquid dried
- water_damage: actively wet, soaked, soggy, or warped from moisture
- none: part clearly visible, no damage at all
- unknown: cannot determine from image quality/angle

SEVERITY GUIDE (base ONLY on what you see in image, not customer words):
- none: no damage visible
- low: minor cosmetic — faint scratch, light scuff, hairline mark, small dent on corner
- medium: clearly visible — moderate dent, visible crack line, obvious tear or stain
- high: severe structural — major deformation, deep crush, safety hazard, large hole

PART MISMATCH RULE: If claimed part is rear_bumper but image shows front_bumper → claim_mismatch, contradicted.

CLAIM
Object: {claim_object}
Images: {', '.join(image_ids)}
User repeated-claims risk: {user_risk_flag}

CONVERSATION
{user_claim}

STEPS
1. Extract EXACT damage and part claimed from conversation.
2. Examine each image. State what object, part, damage you actually see.
3. Compare: does image show claimed damage on claimed part?
   - Yes → supported
   - Clear image resolves it negatively (no damage / wrong part / wrong object) → contradicted
   - Blur/darkness/obstruction prevents determination → not_enough_information
4. evidence_standard_met=true if image is sufficient to evaluate the claim
5. valid_image=false ONLY if: blurry, wrong object, or clearly manipulated
6. Pick severity from image evidence only

ALLOWED VALUES
claim_status: supported | contradicted | not_enough_information
issue_type: dent | scratch | crack | glass_shatter | broken_part | missing_part | torn_packaging | crushed_packaging | water_damage | stain | none | unknown
object_part car: front_bumper | rear_bumper | door | hood | windshield | side_mirror | headlight | taillight | fender | quarter_panel | body | unknown
object_part laptop: screen | keyboard | trackpad | hinge | lid | corner | port | base | body | unknown
object_part package: box | package_corner | package_side | seal | label | contents | item | unknown
severity: none | low | medium | high | unknown
image_quality_flags: blurry_image | cropped_or_obstructed | low_light_or_glare | wrong_angle | wrong_object | wrong_object_part | damage_not_visible | claim_mismatch | possible_manipulation | non_original_image | text_instruction_present | user_history_risk | manual_review_required

Respond with ONLY valid JSON, no markdown:
{{"evidence_standard_met":true,"evidence_standard_met_reason":"","issue_type":"","object_part":"","claim_status":"","claim_status_justification":"","supporting_image_ids":[],"valid_image":true,"severity":"","image_quality_flags":[]}}"""


def _parse_response(raw):
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    return json.loads(raw.strip())


def _sanitize(result, image_ids):
    result = dict(result)
    if result.get("claim_status") not in ALLOWED_CLAIM_STATUS:
        result["claim_status"] = "not_enough_information"
    result["issue_type"] = str(result.get("issue_type","unknown")).lower()
    if result["issue_type"] not in ALLOWED_ISSUE_TYPE:
        result["issue_type"] = "unknown"
    result["object_part"] = str(result.get("object_part","unknown")).lower()
    if result["object_part"] not in ALLOWED_OBJECT_PART:
        result["object_part"] = "unknown"
    result["severity"] = str(result.get("severity","unknown")).lower()
    if result["severity"] not in ALLOWED_SEVERITY:
        result["severity"] = "unknown"
    flags = result.get("image_quality_flags", [])
    result["image_quality_flags"] = [f for f in (flags if isinstance(flags, list) else [])
                                      if isinstance(f, str) and f.lower() in ALLOWED_RISK_FLAGS]
    supporting = result.get("supporting_image_ids", [])
    result["supporting_image_ids"] = [s for s in (supporting if isinstance(supporting, list) else [])
                                       if s in set(image_ids)]
    result["evidence_standard_met"] = bool(result.get("evidence_standard_met", False))
    result["valid_image"] = bool(result.get("valid_image", False))
    result.setdefault("evidence_standard_met_reason", "")
    result.setdefault("claim_status_justification", "")
    return result


def _post_process(result):
    """
    Deterministic correction rules derived from ground-truth error analysis.
    Applied AFTER model output, BEFORE sanitize.
    """
    flags  = result.get("image_quality_flags", [])
    issue  = str(result.get("issue_type","")).lower()
    part   = str(result.get("object_part","")).lower()
    status = result.get("claim_status","")
    sev    = str(result.get("severity","")).lower()

    # ── ISSUE TYPE RULES ──────────────────────────────────────────────────────

    # R1: glass_shatter or crack on mirror/headlight/taillight → broken_part
    if issue in ("glass_shatter", "crack") and part in ("side_mirror","headlight","taillight"):
        result["issue_type"] = "broken_part"
        issue = "broken_part"

    # R2: glass_shatter on laptop screen → crack (screens crack, don't shatter)
    if issue == "glass_shatter" and part == "screen":
        result["issue_type"] = "crack"
        issue = "crack"

    # R3: wrong_object flag → issue must be unknown (can't assess the claimed object)
    if "wrong_object" in flags:
        result["issue_type"] = "unknown"
        issue = "unknown"

    # R4: issue_type=none on a contradicted claim with wrong_object → unknown
    if status == "contradicted" and "wrong_object" in flags and issue == "none":
        result["issue_type"] = "unknown"
        issue = "unknown"

    # ── CLAIM STATUS RULES ────────────────────────────────────────────────────

    # R5: wrong_object → contradicted
    if "wrong_object" in flags:
        result["claim_status"] = "contradicted"
        result["evidence_standard_met"] = True
        status = "contradicted"

    # R6: wrong_object_part flag present → contradicted (image shows car but wrong part)
    if "wrong_object_part" in flags and result.get("claim_status") == "not_enough_information":
        result["claim_status"] = "contradicted"
        result["evidence_standard_met"] = True
        status = "contradicted"

    # R7: evidence_standard_met=false → not_enough_information (hard rule)
    if not result.get("evidence_standard_met", True):
        result["claim_status"] = "not_enough_information"
        status = "not_enough_information"

    # R8: contradicted + image not blurry → evidence_standard_met=true
    if status == "contradicted" and "blurry_image" not in flags:
        result["evidence_standard_met"] = True

    # ── VALID IMAGE RULES ─────────────────────────────────────────────────────

    # R9: wrong_object_part does NOT make image invalid (image is fine, just wrong part)
    if "wrong_object_part" in flags and "wrong_object" not in flags and "blurry_image" not in flags:
        result["valid_image"] = False   # wrong part shown = can't use to evaluate claim

    # R10: cropped_or_obstructed + wrong_angle alone don't invalidate image
    if (result.get("valid_image") is False
            and "blurry_image" not in flags
            and "wrong_object" not in flags
            and "possible_manipulation" not in flags
            and "wrong_object_part" not in flags):
        result["valid_image"] = True

    # ── SEVERITY RULES ────────────────────────────────────────────────────────

    # R11: issue=none → severity=none
    if result.get("issue_type") == "none":
        result["severity"] = "none"
        sev = "none"

    # R12: issue=unknown + status=not_enough_information → severity=unknown
    if result.get("issue_type") == "unknown" and result.get("claim_status") == "not_enough_information":
        result["severity"] = "unknown"
        sev = "unknown"

    # R13: wrong_object contradicted → severity=low (deceptive submission, minor risk)
    if "wrong_object" in flags and result.get("claim_status") == "contradicted":
        result["severity"] = "low"
        sev = "low"

    # R14: crack on screen/windshield → medium (never high for crack-in-one-piece)
    if result.get("issue_type") == "crack" and part in ("screen","windshield","lid"):
        if result.get("severity") == "high":
            result["severity"] = "medium"
            sev = "medium"

    # R15: broken_part on mirror/headlight/taillight → medium
    if result.get("issue_type") == "broken_part" and part in ("side_mirror","headlight","taillight"):
        if result.get("severity") in ("high","low","unknown"):
            result["severity"] = "medium"
            sev = "medium"

    # R16: scratch → low (scratches are cosmetic)
    if result.get("issue_type") == "scratch" and result.get("severity") in ("medium","high"):
        result["severity"] = "low"
        sev = "low"

    # R17: dent on corner/minor area → low
    if result.get("issue_type") == "dent" and part in ("corner","package_corner") and sev == "medium":
        result["severity"] = "low"
        sev = "low"

    # R18: wrong_object_part contradicted with visible major damage → high
    if ("wrong_object_part" in flags and result.get("claim_status") == "contradicted"
            and result.get("issue_type") not in ("none","unknown","scratch")
            and sev in ("unknown","low","medium")):
        result["severity"] = "high"

    return result


def _call_model(image_paths, prompt):
    content = [{"type": "text", "text": prompt}]
    for path in image_paths:
        if os.path.exists(path):
            content.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/jpeg;base64,{image_to_base64(path)}"}
            })
    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": content}],
        temperature=0,
        max_tokens=600,
    )
    return response.choices[0].message.content


def analyze_claim(image_paths, user_claim, claim_object, image_ids, user_risk):
    valid_paths, valid_ids = [], []
    for path, img_id in zip(image_paths, image_ids):
        if not os.path.exists(path):
            print(f"  WARNING: image not found: {path}")
            continue
        try:
            with PIL.Image.open(path) as img:
                img.verify()
            valid_paths.append(path)
            valid_ids.append(img_id)
        except Exception as e:
            print(f"  WARNING: could not open {path}: {e}")

    if not valid_ids:
        print("  ERROR: no valid images found.")
        result = dict(SAFE_DEFAULT)
        result["evidence_standard_met_reason"] = "No valid images found."
        return result

    last_error = None
    result = None

    for attempt in range(2):
        try:
            if attempt > 0:
                time.sleep(3)
            prompt = build_prompt(user_claim, claim_object, valid_ids, user_risk, retry=(attempt == 1))
            raw = _call_model(valid_paths, prompt)
            result = _parse_response(raw)
            break
        except json.JSONDecodeError as e:
            last_error = e
            print(f"  WARNING: JSON parse failed attempt {attempt+1}: {e}")
        except Exception as e:
            err_str = str(e)
            print(f"  OpenRouter Error: {err_str}")
            if "429" in err_str and attempt == 0:
                print("  Rate limited — waiting 15s before retry...")
                time.sleep(15)
                continue
            return dict(SAFE_DEFAULT)

    if result is None:
        print(f"  ERROR: all attempts failed: {last_error}")
        result = dict(SAFE_DEFAULT)
        result["evidence_standard_met_reason"] = "Could not parse model response after retry."
        return result

    result = _post_process(result)
    result = _sanitize(result, valid_ids)
    return result
