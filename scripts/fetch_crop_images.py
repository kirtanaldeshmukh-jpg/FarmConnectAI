"""
Fetch individual real crop photographs from Wikipedia / Wikimedia Commons REST API,
optimize them as WebP thumbnails in backend/uploads/crops/, and store attribution metadata.
"""
import json
from pathlib import Path
from io import BytesIO
import time
import urllib.parse
import httpx
from PIL import Image

ROOT_DIR = Path(__file__).resolve().parents[1]
CROPS_IMG_DIR = ROOT_DIR / "backend" / "uploads" / "crops"
MANIFEST_PATH = ROOT_DIR / "scripts" / "crop_images_manifest.json"

# Mapping of crop slug -> Wikipedia page title for genuine individual photographs
CROP_WIKI_MAP = {
    # Cereals & Millets
    "rice": "Rice",
    "wheat": "Wheat",
    "maize": "Maize",
    "ragi": "Eleusine_coracana",
    "jowar": "Sorghum",
    "bajra": "Pearl_millet",
    "barley": "Barley",
    "oats": "Oat",
    # Vegetables
    "tomato": "Tomato",
    "onion": "Onion",
    "potato": "Potato",
    "brinjal": "Eggplant",
    "cabbage": "Cabbage",
    "cauliflower": "Cauliflower",
    "carrot": "Carrot",
    "beans": "Green_bean",
    "green-chilli": "Chili_pepper",
    "capsicum": "Bell_pepper",
    "cucumber": "Cucumber",
    "okra": "Okra",
    "spinach": "Spinach",
    "radish": "Radish",
    "beetroot": "Beetroot",
    "pumpkin": "Pumpkin",
    "bottle-gourd": "Calabash",
    "bitter-gourd": "Momordica_charantia",
    "ridge-gourd": "Luffa_acutangula",
    "snake-gourd": "Trichosanthes_cucumerina",
    "drumstick": "Moringa_oleifera",
    "peas": "Pea",
    "sweet-corn": "Sweet_corn",
    "garlic": "Garlic",
    "ginger": "Ginger",
    # Fruits
    "mango": "Mango",
    "banana": "Banana",
    "apple": "Apple",
    "orange": "Orange_(fruit)",
    "grapes": "Grape",
    "papaya": "Papaya",
    "pineapple": "Pineapple",
    "watermelon": "Watermelon",
    "muskmelon": "Cantaloupe",
    "pomegranate": "Pomegranate",
    "guava": "Guava",
    "lemon": "Lemon",
    "jackfruit": "Jackfruit",
    "sapota": "Manilkara_zapota",
    "coconut": "Coconut",
    "dragon-fruit": "Pitaya",
    "avocado": "Avocado",
    "custard-apple": "Sugar_apple",
    # Pulses
    "toor-dal": "Pigeon_pea",
    "green-gram": "Mung_bean",
    "black-gram": "Vigna_mungo",
    "bengal-gram": "Chickpea",
    "chickpeas": "Chana_dal",
    "lentils": "Lentil",
    "field-peas": "Split_pea",
    # Spices
    "turmeric": "Turmeric",
    "coriander": "Coriander",
    "cumin": "Cumin",
    "black-pepper": "Black_pepper",
    "cardamom": "Cardamom",
    "cloves": "Clove",
    "cinnamon": "Cinnamon",
    "dry-chilli": "Cayenne_pepper",
    "fenugreek": "Fenugreek",
    "fennel": "Fennel",
    # Commercial & Oilseeds
    "groundnut": "Peanut",
    "soybean": "Soybean",
    "sunflower": "Common_sunflower",
    "sesame": "Sesame",
    "cotton": "Cotton",
    "sugarcane": "Sugarcane",
    "mustard": "Mustard_seed",
    "coffee": "Coffee_bean",
    "tea": "Tea",
}


def main():
    CROPS_IMG_DIR.mkdir(parents=True, exist_ok=True)
    manifest = {}
    if MANIFEST_PATH.exists():
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    headers = {
        "User-Agent": "SmartFarmerMarketStudentProject/1.0 (https://github.com/smartfarmer-project; academic use)"
    }

    with httpx.Client(timeout=20.0, headers=headers, follow_redirects=True) as client:
        for slug, wiki_title in CROP_WIKI_MAP.items():
            out_file = CROPS_IMG_DIR / f"{slug}.webp"
            if out_file.exists() and slug in manifest:
                print(f"[SKIP] {slug} already downloaded")
                continue

            summary_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(wiki_title)}"
            try:
                r = client.get(summary_url)
                if r.status_code != 200:
                    print(f"[WARN] {slug}: summary HTTP {r.status_code}")
                    continue
                data = r.json()
                thumb = data.get("thumbnail", {}).get("source") or data.get("originalimage", {}).get("source")
                if not thumb:
                    print(f"[WARN] {slug}: no thumbnail on Wikipedia")
                    continue

                img_resp = client.get(thumb)
                if img_resp.status_code != 200:
                    print(f"[WARN] {slug}: image HTTP {img_resp.status_code}")
                    continue

                im = Image.open(BytesIO(img_resp.content)).convert("RGB")
                if im.width > 640:
                    ratio = 640 / float(im.width)
                    im = im.resize((640, max(1, int(im.height * ratio))), Image.Resampling.LANCZOS)
                im.save(out_file, format="WEBP", quality=82, method=6)

                page_url = data.get("content_urls", {}).get("desktop", {}).get("page", f"https://en.wikipedia.org/wiki/{wiki_title}")
                manifest[slug] = {
                    "image_url": f"/uploads/crops/{slug}.webp",
                    "source_attribution": f"Wikimedia Commons / Wikipedia ({page_url})",
                    "license_info": "Wikimedia Commons Open License (via Wikipedia REST API)",
                    "source_image_url": thumb,
                }
                print(f"[OK] {slug} -> {out_file.name}")
                time.sleep(0.15)
            except Exception as exc:
                print(f"[ERR] {slug}: {exc}")

    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Done. Manifest entries: {len(manifest)}")


if __name__ == "__main__":
    main()
