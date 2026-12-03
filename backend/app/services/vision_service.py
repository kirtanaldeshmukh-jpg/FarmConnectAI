from io import BytesIO
from typing import Any, Dict, List
import numpy as np
from PIL import Image, UnidentifiedImageError

# Color & visual centroid profiles in normalized RGB + HSV cues for common Indian crops.
# Prototype heuristic classifier; always prompts farmer confirmation and never diagnoses disease.
CROP_VISUAL_PROFILES: List[Dict[str, Any]] = [
    {"name": "Tomato", "category": "Vegetables", "rgb": (0.76, 0.22, 0.18), "sat_min": 0.45},
    {"name": "Red Chilli", "category": "Spices", "rgb": (0.72, 0.16, 0.14), "sat_min": 0.50},
    {"name": "Onion", "category": "Vegetables", "rgb": (0.64, 0.34, 0.36), "sat_min": 0.25},
    {"name": "Potato", "category": "Vegetables", "rgb": (0.62, 0.50, 0.36), "sat_min": 0.18},
    {"name": "Banana", "category": "Fruits", "rgb": (0.82, 0.72, 0.24), "sat_min": 0.45},
    {"name": "Mango", "category": "Fruits", "rgb": (0.82, 0.60, 0.18), "sat_min": 0.45},
    {"name": "Turmeric", "category": "Spices", "rgb": (0.78, 0.52, 0.12), "sat_min": 0.50},
    {"name": "Maize", "category": "Cereals and Millets", "rgb": (0.80, 0.68, 0.22), "sat_min": 0.40},
    {"name": "Green Chilli", "category": "Vegetables", "rgb": (0.24, 0.56, 0.22), "sat_min": 0.35},
    {"name": "Okra", "category": "Vegetables", "rgb": (0.28, 0.52, 0.24), "sat_min": 0.30},
    {"name": "Spinach", "category": "Vegetables", "rgb": (0.18, 0.44, 0.18), "sat_min": 0.30},
    {"name": "Ragi", "category": "Cereals and Millets", "rgb": (0.44, 0.27, 0.20), "sat_min": 0.20},
    {"name": "Rice", "category": "Cereals and Millets", "rgb": (0.84, 0.82, 0.74), "sat_min": 0.05},
    {"name": "Pomegranate", "category": "Fruits", "rgb": (0.68, 0.20, 0.24), "sat_min": 0.40},
    {"name": "Groundnut", "category": "Commercial and Oilseed Crops", "rgb": (0.68, 0.54, 0.38), "sat_min": 0.20},
    {"name": "Brinjal", "category": "Vegetables", "rgb": (0.36, 0.20, 0.38), "sat_min": 0.25},
]


def _extract_image_stats(raw_bytes: bytes) -> Dict[str, float]:
    try:
        img = Image.open(BytesIO(raw_bytes)).convert("RGB").resize((128, 128))
    except UnidentifiedImageError as exc:
        raise ValueError("Invalid image file") from exc

    arr = np.asarray(img, dtype=np.float32) / 255.0
    hsv = np.asarray(img.convert("HSV"), dtype=np.float32) / 255.0

    # Focus on center 70% region to reduce background clutter
    h, w, _ = arr.shape
    c_arr = arr[int(h * 0.15):int(h * 0.85), int(w * 0.15):int(w * 0.85)]
    c_hsv = hsv[int(h * 0.15):int(h * 0.85), int(w * 0.15):int(w * 0.85)]

    mean_rgb = c_arr.mean(axis=(0, 1))
    std_rgb = c_arr.std(axis=(0, 1))
    mean_sat = float(c_hsv[:, :, 1].mean())
    mean_val = float(c_hsv[:, :, 2].mean())
    dark_pixel_ratio = float((c_hsv[:, :, 2] < 0.22).mean())

    return {
        "r": float(mean_rgb[0]),
        "g": float(mean_rgb[1]),
        "b": float(mean_rgb[2]),
        "color_std": float(std_rgb.mean()),
        "saturation": mean_sat,
        "brightness": mean_val,
        "dark_spot_ratio": dark_pixel_ratio,
    }


def identify_crop_from_image(raw_bytes: bytes) -> Dict[str, Any]:
    stats = _extract_image_stats(raw_bytes)
    vec = np.array([stats["r"], stats["g"], stats["b"]])

    scored = []
    for prof in CROP_VISUAL_PROFILES:
        ref = np.array(prof["rgb"])
        dist = float(np.linalg.norm(vec - ref))
        sat_penalty = max(0.0, prof["sat_min"] - stats["saturation"]) * 0.8
        score = float(np.exp(-4.0 * (dist + sat_penalty)))
        scored.append(
            {
                "crop_name": prof["name"],
                "category": prof["category"],
                "raw_score": score,
            }
        )

    scored.sort(key=lambda x: x["raw_score"], reverse=True)
    top3 = scored[:3]
    total = sum(x["raw_score"] for x in top3) or 1.0
    candidates = [
        {
            "crop_name": item["crop_name"],
            "category": item["category"],
            "confidence": round(item["raw_score"] / total, 3),
        }
        for item in top3
    ]

    return {
        "top_candidates": candidates,
        "model_note": (
            "Color-and-saturation visual similarity prototype (not a deep CNN or plant disease classifier). "
            "Please confirm the suggested crop name before publishing."
        ),
        "requires_user_confirmation": True,
    }


def grade_produce_image(raw_bytes: bytes) -> Dict[str, Any]:
    stats = _extract_image_stats(raw_bytes)
    # Higher brightness/color uniformity & fewer dark blemishes score higher
    uniformity = max(0.0, 1.0 - stats["color_std"] * 2.2)
    cleanliness = max(0.0, 1.0 - stats["dark_spot_ratio"] * 2.5)
    vibrancy = min(1.0, stats["saturation"] * 1.15 + stats["brightness"] * 0.35)
    composite = 0.45 * cleanliness + 0.35 * uniformity + 0.20 * vibrancy

    if composite >= 0.70 and stats["dark_spot_ratio"] < 0.12:
        grade = "Grade A"
        conf = min(0.92, round(0.65 + (composite - 0.70), 2))
    elif composite >= 0.48:
        grade = "Grade B"
        conf = round(0.60 + abs(composite - 0.58) * 0.4, 2)
    else:
        grade = "Grade C"
        conf = round(0.58 + (0.48 - composite) * 0.5, 2)

    return {
        "suggested_grade": grade,
        "confidence": min(0.95, max(0.50, conf)),
        "visual_metrics": {
            "color_uniformity_score": round(uniformity, 3),
            "surface_cleanliness_score": round(cleanliness, 3),
            "dark_blemish_ratio": round(stats["dark_spot_ratio"], 3),
            "brightness": round(stats["brightness"], 3),
            "saturation": round(stats["saturation"], 3),
        },
        "prototype_disclaimer": (
            "Prototype image-assisted quality assessment using color uniformity and blemish ratios. "
            "Not trained on a certified APMC grading dataset; manual correction by farmer/grader is recommended."
        ),
        "manual_override_allowed": True,
    }
