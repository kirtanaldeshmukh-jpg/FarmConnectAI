from datetime import date, timedelta
import json
from pathlib import Path
from sqlalchemy.orm import Session
from app.core.security import hash_password
from app.database.session import SessionLocal
from app.models.catalogue import Crop, CropCategory, CropImage
from app.models.engagement import GroupSelling, GroupSellingMember, PriceAlert
from app.models.market import DataSource, Market
from app.models.marketplace import CropListing
from app.models.user import BuyerProfile, FarmerProfile, User
from app.services.traceability_service import generate_listing_traceability
from app.database.warehouse_seed import seed_warehouses

ROOT_DIR = Path(__file__).resolve().parents[3]
MANIFEST_PATH = ROOT_DIR / "scripts" / "crop_images_manifest.json"

CATEGORIES = [
    {
        "name": "Cereals and Millets",
        "name_kn": "ಧಾನ್ಯಗಳು ಮತ್ತು ಸಿರಿಧಾನ್ಯಗಳು",
        "slug": "cereals-and-millets",
        "description": "Staple food grains including paddy/rice, wheat, maize, ragi, jowar, bajra, barley, and oats.",
        "display_order": 1,
    },
    {
        "name": "Vegetables",
        "name_kn": "ತರಕಾರಿಗಳು",
        "slug": "vegetables",
        "description": "Fresh vegetables traded across Karnataka APMCs including tomato, onion, potato, gourds, and greens.",
        "display_order": 2,
    },
    {
        "name": "Fruits",
        "name_kn": "ಹಣ್ಣುಗಳು",
        "slug": "fruits",
        "description": "Horticultural fruits including mango, banana, pomegranate, grapes, papaya, coconut, and sapota.",
        "display_order": 3,
    },
    {
        "name": "Pulses",
        "name_kn": "ಬೇಳೆಕಾಳುಗಳು",
        "slug": "pulses",
        "description": "Protein-rich legumes including toor dal, green gram, black gram, Bengal gram, and lentils.",
        "display_order": 4,
    },
    {
        "name": "Spices",
        "name_kn": "ಮಸಾಲೆ ಪದಾರ್ಥಗಳು",
        "slug": "spices",
        "description": "Aromatic Indian spices including turmeric, ginger, garlic, pepper, cardamom, and dry chilli.",
        "display_order": 5,
    },
    {
        "name": "Commercial and Oilseed Crops",
        "name_kn": "ವಾಣಿಜ್ಯ ಮತ್ತು ಎಣ್ಣೆಕಾಳು ಬೆಳೆಗಳು",
        "slug": "commercial-and-oilseed-crops",
        "description": "Groundnut, soybean, sunflower, cotton, sugarcane, mustard, coffee, and tea.",
        "display_order": 6,
    },
]

# Complete catalogue covering every item specified in Section 4
CROPS_DATA = [
    # Cereals & Millets
    ("cereals-and-millets", "Rice", "ಅಕ್ಕಿ / ಭತ್ತ", "rice", "Paddy(Dhan)(Common)", "Sona Masoori / Jaya", "Major staple cereal cultivated across Cauvery and Tungabhadra basins in Karnataka.", "Kharif & Summer", "Nov - Jan, Apr - May"),
    ("cereals-and-millets", "Wheat", "ಗೋಧಿ", "wheat", "Wheat", "Lokwan / DWR-162", "Rabi cereal grown in northern Karnataka districts such as Dharwad, Belagavi, and Gadag.", "Rabi", "Feb - Apr"),
    ("cereals-and-millets", "Maize", "ಮೆಕ್ಕೆಜೋಳ", "maize", "Maize", "Hybrid Yellow", "High-yielding feed and food grain grown across Davanagere, Haveri, and Belagavi.", "Kharif & Rabi", "Oct - Dec, Mar - Apr"),
    ("cereals-and-millets", "Ragi", "ರಾಗಿ", "ragi", "Ragi (Finger Millet)", "GPU-28 / Indaf", "Nutritious finger millet widely grown across southern Karnataka districts.", "Kharif", "Nov - Jan"),
    ("cereals-and-millets", "Jowar", "ಜೋಳ", "jowar", "Jowar(Sorghum)", "Maldandi M35-1", "Drought-resilient sorghum staple grown extensively in North Karnataka.", "Kharif & Rabi", "Jan - Mar"),
    ("cereals-and-millets", "Bajra", "ಸಜ್ಜೆ", "bajra", "Bajra(Pearl Millet/Cumbu)", "ICTP-8203", "Pearl millet suited to arid and semi-arid districts of Karnataka.", "Kharif", "Oct - Nov"),
    ("cereals-and-millets", "Barley", "ಬಾರ್ಲಿ", "barley", "Barley (Jau)", "RD-2552", "Cereal grain used for malt, animal feed, and human nutrition.", "Rabi", "Mar - Apr"),
    ("cereals-and-millets", "Oats", "ಓಟ್ಸ್", "oats", "Oats", "Kent", "Nutritious winter cereal grain and fodder crop.", "Rabi", "Mar - Apr"),

    # Vegetables
    ("vegetables", "Tomato", "ಟೊಮೆಟೊ", "tomato", "Tomato", "Nati / Hybrid Arka Rakshak", "Major perishable vegetable traded heavily at Kolar, Chikkaballapura, and Bengaluru APMCs.", "Year-round", "Peak May - Sep"),
    ("vegetables", "Onion", "ಈರುಳ್ಳಿ", "onion", "Onion", "Bellary Red / Bhima Super", "Key commercial bulb vegetable from Chitradurga, Gadag, Dharwad, and Vijayapura.", "Kharif & Rabi", "Oct - Dec, Mar - May"),
    ("vegetables", "Potato", "ಆಲೂಗಡ್ಡೆ", "potato", "Potato", "Kufri Jyoti", "Widely grown tuber crop in Hassan, Chikkaballapura, and Kolar districts.", "Kharif & Rabi", "Sep - Nov, Feb - Mar"),
    ("vegetables", "Brinjal", "ಬದನೆಕಾಯಿ", "brinjal", "Brinjal", "Mattu Gulla / Arka Keshav", "Popular culinary vegetable cultivated year-round across Karnataka.", "Year-round", "Continuous"),
    ("vegetables", "Cabbage", "ಎಲೆಕೋಸು", "cabbage", "Cabbage", "Golden Acre", "Cool-season leafy head vegetable grown around Bengaluru Rural, Kolar, and Belagavi.", "Rabi & Kharif", "Oct - Mar"),
    ("vegetables", "Cauliflower", "ಹೂಕೋಸು", "cauliflower", "Cauliflower", "Snowball 16", "Cruciferous vegetable cultivated in peri-urban and plateau regions.", "Rabi", "Nov - Feb"),
    ("vegetables", "Carrot", "ಕ್ಯಾರೆಟ್", "carrot", "Carrot", "Ooty / Kuroda", "Root vegetable rich in beta-carotene grown in Kolar, Chikkaballapura, and Nilgiri belts.", "Rabi & Summer", "Oct - Mar"),
    ("vegetables", "Beans", "ಬೀನ್ಸ್", "beans", "French Beans (Frasbean)", "Arka Komal", "Fresh tender green beans widely traded at Bengaluru and Kolar markets.", "Kharif & Rabi", "Aug - Feb"),
    ("vegetables", "Green Chilli", "ಹಸಿ ಮೆಣಸಿನಕಾಯಿ", "green-chilli", "Green Chilli", "Guntur / Byadgi Green", "Pungent fresh green chillies traded daily across all Karnataka APMCs.", "Kharif & Rabi", "Sep - Mar"),
    ("vegetables", "Capsicum", "ದೊಡ್ಡ ಮೆಣಸಿನಕಾಯಿ", "capsicum", "Capsicum", "California Wonder / Indra", "Sweet bell pepper grown in open fields and polyhouses around Bengaluru and Kolar.", "Year-round", "Continuous"),
    ("vegetables", "Cucumber", "ಸೌತೆಕಾಯಿ", "cucumber", "Cucumbar(Kheera)", "Poinsett / Hybrid", "Refreshing cucurbit grown across summer and kharif seasons.", "Summer & Kharif", "Mar - Aug"),
    ("vegetables", "Okra", "ಬೆಂಡೆಕಾಯಿ", "okra", "Bhindi(Ladies Finger)", "Arka Anamika", "Tender okra pods grown year-round in warm Indian climates.", "Summer & Kharif", "Apr - Oct"),
    ("vegetables", "Spinach", "ಪಾಲಕ್ ಸೊಪ್ಪು", "spinach", "Spinach", "All Green", "Fast-growing leafy green vegetable harvested in multiple cuttings.", "Year-round", "Continuous"),
    ("vegetables", "Radish", "ಮೂಲಂಗಿ", "radish", "Raddish", "Pusa Chetki", "Crisp root vegetable with short 35-45 day crop cycle.", "Year-round", "Continuous"),
    ("vegetables", "Beetroot", "ಬೀಟ್‌ರೂಟ್", "beetroot", "Beetroot", "Detroit Dark Red", "Nutrient-dense root vegetable cultivated in Kolar and Hassan.", "Rabi & Kharif", "Oct - Mar"),
    ("vegetables", "Pumpkin", "ಕುಂಬಳಕಾಯಿ", "pumpkin", "Pumpkin", "Arka Suryamukhi", "Long-keeping cucurbit fruit vegetable used across Karnataka cuisine.", "Kharif & Summer", "Sep - Dec"),
    ("vegetables", "Bottle Gourd", "ಸೋರೆಕಾಯಿ", "bottle-gourd", "Bottle Gourd", "Arka Bahar", "Fast-yielding vine vegetable suitable for smallholder trellises.", "Summer & Kharif", "Mar - Oct"),
    ("vegetables", "Bitter Gourd", "ಹಾಗಲಕಾಯಿ", "bitter-gourd", "Bitter Gourd", "Coimbatore Long", "Medicinal and culinary cucurbit vegetable.", "Summer & Kharif", "Apr - Oct"),
    ("vegetables", "Ridge Gourd", "ಹೀರೆಕಾಯಿ", "ridge-gourd", "Ridgeguard(Tori)", "Jaipur Long", "Ribbed gourd widely grown in coastal and southern Karnataka.", "Kharif & Summer", "Apr - Oct"),
    ("vegetables", "Snake Gourd", "ಪಡವಲಕಾಯಿ", "snake-gourd", "Snakeguard", "CO-1 / TA-19", "Slender gourd cultivated in humid and irrigated belts.", "Kharif & Summer", "May - Oct"),
    ("vegetables", "Drumstick", "ನುಗ್ಗೆಕಾಯಿ", "drumstick", "Drumstick", "PKM-1 / Bhagya", "Perennial moringa pods in high demand across South Indian markets.", "Year-round", "Feb - Jul"),
    ("vegetables", "Peas", "ಬಟಾಣಿ", "peas", "Peas Wet", "Arkel / Bonneville", "Fresh green garden peas grown in cool plateau regions.", "Rabi", "Nov - Feb"),
    ("vegetables", "Sweet Corn", "ಸಿಹಿ ಜೋಳ", "sweet-corn", "Sweet Corn", "Sugar-75", "Fresh golden sweet corn cobs harvested for urban retail markets.", "Kharif & Rabi", "Sep - Mar"),
    ("vegetables", "Garlic", "ಬೆಳ್ಳುಳ್ಳಿ", "garlic", "Garlic", "Yamuna Safed", "Bulb crop used as both vegetable and spice with strong storage life.", "Rabi", "Feb - Apr"),
    ("vegetables", "Ginger", "ಶುಂಠಿ", "ginger", "Ginger(Green)", "Rio-de-Janeiro / Himachal", "Rhizome crop grown prominently in Shivamogga, Hassan, and Kodagu.", "Kharif", "Dec - Feb"),

    # Fruits
    ("fruits", "Mango", "ಮಾವಿನಹಣ್ಣು", "mango", "Mango", "Alphonso / Badami / Mallika", "King of Indian fruits; Ramanagara, Kolar, and Dharwad are major Karnataka belts.", "Summer", "Apr - Jul"),
    ("fruits", "Banana", "ಬಾಳೆಹಣ್ಣು", "banana", "Banana", "Yelakki / Robusta / Nanjanagud Rasabale", "Year-round fruit staple across Mysuru, Mandya, Chamarajanagar, and Ballari.", "Year-round", "Continuous"),
    ("fruits", "Apple", "ಸೇಬು", "apple", "Apple", "Royal Delicious / Shimla", "Temperate fruit traded wholesale across major Karnataka city mandis.", "Autumn", "Aug - Nov"),
    ("fruits", "Orange", "ಕಿತ್ತಳೆ", "orange", "Orange", "Coorg Mandarin / Nagpur", "Citrus fruit including GI-tagged Coorg Mandarin.", "Winter", "Nov - Feb"),
    ("fruits", "Grapes", "ದ್ರಾಕ್ಷಿ", "grapes", "Grapes", "Thompson Seedless / Bangalore Blue", "Table and wine grapes cultivated in Vijayapura, Bagalkot, and Chikkaballapura.", "Winter & Summer", "Jan - Apr"),
    ("fruits", "Papaya", "ಪಪ್ಪಾಯಿ", "papaya", "Papaya", "Red Lady Taiwan", "High-yielding tropical fruit harvested continuously from month 9.", "Year-round", "Continuous"),
    ("fruits", "Pineapple", "ಅನಾನಸ್", "pineapple", "Pine Apple", "Kew / Queen", "Tropical fruit cultivated in Shivamogga and Uttara Kannada.", "Summer & Monsoon", "May - Sep"),
    ("fruits", "Watermelon", "ಕಲ್ಲಂಗಡಿ", "watermelon", "Water Melon", "Kiran / Sugar Baby", "Summer melon grown extensively across riverbeds and irrigated farms.", "Summer", "Feb - May"),
    ("fruits", "Muskmelon", "ಖರ್ಬೂಜ", "muskmelon", "Karbuja(Musk Melon)", "Madhu / Kundan", "Sweet aromatic summer fruit.", "Summer", "Feb - May"),
    ("fruits", "Pomegranate", "ದಾಳಿಂಬೆ", "pomegranate", "Pomegranate", "Bhagwa / Kesar", "High-value export fruit grown in Koppal, Ballari, Chitradurga, and Vijayapura.", "Year-round", "Aug - Dec, Feb - Apr"),
    ("fruits", "Guava", "ಸೀಬೆಹಣ್ಣು", "guava", "Guava", "Allahabad Safeda / Taiwan Pink", "Hardy orchard fruit rich in vitamin C.", "Winter & Monsoon", "Aug - Jan"),
    ("fruits", "Lemon", "ನಿಂಬೆಹಣ್ಣು", "lemon", "Lime", "Kagzi Lime", "Citrus fruit cultivated widely in Vijayapura and Kalaburagi.", "Year-round", "Continuous"),
    ("fruits", "Jackfruit", "ಹಲಸಿನ ಹಣ್ಣು", "jackfruit", "Jack Fruit", "Siddu / Gumless", "Large nutritious fruit abundant across Tumakuru, Malnad, and coastal Karnataka.", "Summer", "Mar - Jul"),
    ("fruits", "Sapota", "ಸಪೋಟ / ಚಿಕ್ಕು", "sapota", "Sapota", "Cricket Ball / Kalipatti", "Sweet chikoo fruit grown in Dharwad, Belagavi, and Kolar.", "Winter & Summer", "Dec - May"),
    ("fruits", "Coconut", "ತೆಂಗಿನಕಾಯಿ", "coconut", "Coconut", "Tiptur Tall", "Major plantation crop of Tumakuru, Hassan, and coastal Karnataka.", "Year-round", "Continuous"),
    ("fruits", "Dragon Fruit", "ಡ್ರ್ಯಾಗನ್ ಫ್ರೂಟ್", "dragon-fruit", "Dragon Fruit", "Red Flesh / White Flesh", "Emerging high-value cactus fruit adopted by progressive Karnataka growers.", "Monsoon & Autumn", "Jun - Nov"),
    ("fruits", "Avocado", "ಬೆಣ್ಣೆ ಹಣ್ಣು", "avocado", "Avocado", "Hass / Coorg Butter Fruit", "Nutrient-rich butter fruit grown in Kodagu and Chikkamagaluru estates.", "Monsoon", "Jul - Oct"),
    ("fruits", "Custard Apple", "ಸೀತಾಫಲ", "custard-apple", "Custard Apple (Sharifa)", "Balanagar / NMK-1", "Drought-tolerant fruit crop suited to dryland orchards.", "Autumn", "Sep - Dec"),

    # Pulses
    ("pulses", "Toor Dal", "ತೊಗರಿ ಬೇಳೆ", "toor-dal", "Arhar (Tur/Red Gram)(Whole)", "Maruti / TS-3R", "Primary pulse crop of Kalaburagi, Yadgir, and Bidar (Tur Bowl of Karnataka).", "Kharif", "Dec - Feb"),
    ("pulses", "Green Gram", "ಹೆಸರು ಕಾಳು", "green-gram", "Green Gram (Moong)(Whole)", "BGS-9 / Pusa Vishal", "Short-duration Kharif and summer pulse.", "Kharif & Summer", "Aug - Oct"),
    ("pulses", "Black Gram", "ಉದ್ದಿನ ಕಾಳು", "black-gram", "Black Gram (Urd Beans)(Whole)", "TAU-1 / DU-1", "Pulse essential to South Indian cuisine grown in Bidar and Kalaburagi.", "Kharif", "Sep - Nov"),
    ("pulses", "Bengal Gram", "ಕಡಲೆ ಕಾಳು", "bengal-gram", "Bengal Gram(Gram)(Whole)", "JG-11 / Annigeri-1", "Major Rabi pulse crop grown across black soils of North Karnataka.", "Rabi", "Jan - Mar"),
    ("pulses", "Chickpeas", "ಕಾಬೂಲಿ ಕಡಲೆ", "chickpeas", "Kabuli Chana(Chickpeas-White)", "Kabuli KAK-2", "Large cream-seeded chickpea variety valued for direct wholesale demand.", "Rabi", "Feb - Apr"),
    ("pulses", "Lentils", "ಮಸೂರ್ ಬೇಳೆ", "lentils", "Lentil (Masur)(Whole)", "PL-406", "Nutritious cool-season pulse.", "Rabi", "Feb - Apr"),
    ("pulses", "Field Peas", "ಒಣ ಬಟಾಣಿ", "field-peas", "Peas(Dry)", "Rachna / Aparna", "Dried pulse peas traded for dal milling and culinary flour.", "Rabi", "Feb - Mar"),

    # Spices
    ("spices", "Turmeric", "ಅರಿಶಿನ", "turmeric", "Turmeric", "Salem / Erode / Chamarajanagar", "Curcumin-rich spice grown in Chamarajanagar, Mysuru, and Belagavi.", "Kharif", "Jan - Mar"),
    ("spices", "Coriander", "ಕೊತ್ತಂಬರಿ ಬೀಜ", "coriander", "Coriander(Leaves)", "CS-6 / Sadhana", "Aromatic spice seed and fresh herb crop.", "Rabi", "Feb - Apr"),
    ("spices", "Cumin", "ಜೀರಿಗೆ", "cumin", "Cummin Seed(Jeera)", "GC-4", "High-value aromatic spice seed.", "Rabi", "Feb - Mar"),
    ("spices", "Black Pepper", "ಕಾಳು ಮೆಣಸು", "black-pepper", "Black Pepper", "Panniyur-1 / Karimunda", "King of spices intercropped in Kodagu, Chikkamagaluru, and Uttara Kannada.", "Winter", "Dec - Mar"),
    ("spices", "Cardamom", "ಏಲಕ್ಕಿ", "cardamom", "Cardamoms", "Malabar / Green Gold", "Queen of spices cultivated in Western Ghats shade plantations.", "Autumn & Winter", "Sep - Jan"),
    ("spices", "Cloves", "ಲವಂಗ", "cloves", "Cloves", "Zanzibar / Local", "Aromatic dried flower buds from humid coastal/Malnad estates.", "Winter", "Dec - Feb"),
    ("spices", "Cinnamon", "ದಾಲ್ಚಿನ್ನಿ", "cinnamon", "Cinnamon", "Navashree", "Aromatic spice bark grown in Western Ghats and coastal belts.", "Monsoon", "Jun - Sep"),
    ("spices", "Dry Chilli", "ಒಣ ಮೆಣಸಿನಕಾಯಿ", "dry-chilli", "Dry Chillies", "Byadgi Dabbi / Kaddi", "Famous GI-tagged Byadgi chilli from Haveri, Dharwad, and Ballari.", "Kharif & Rabi", "Jan - Apr"),
    ("spices", "Fenugreek", "ಮೆಂತ್ಯ", "fenugreek", "Methi(Leaves)", "Kasuri / Pusa Early Bunching", "Aromatic spice seed and leafy green grown in Rabi season.", "Rabi", "Jan - Mar"),
    ("spices", "Fennel", "ಸೋಂಪು", "fennel", "Soanf", "RF-101 / Gujarat Fennel", "Sweet aromatic spice seed crop cultivated in dry plateau belts.", "Rabi", "Feb - Apr"),

    # Commercial & Oilseeds
    ("commercial-and-oilseed-crops", "Groundnut", "ಶೇಂಗಾ / ಕಡಲೆಕಾಯಿ", "groundnut", "Groundnut", "TMV-2 / GPBD-4", "Major oilseed crop in Chitradurga, Tumakuru, Gadag, and Raichur.", "Kharif & Summer", "Oct - Dec, Apr - May"),
    ("commercial-and-oilseed-crops", "Soybean", "ಸೋಯಾಬೀನ್", "soybean", "Soyabean", "JS-335 / DSb-21", "Protein & oilseed crop grown prominently in Bidar, Belagavi, and Dharwad.", "Kharif", "Oct - Nov"),
    ("commercial-and-oilseed-crops", "Sunflower", "ಸೂರ್ಯಕಾಂತಿ", "sunflower", "Sunflower", "KBSH-44", "Edible oilseed crop cultivated across Raichur, Koppal, and Vijayapura.", "Kharif & Rabi", "Nov - Mar"),
    ("commercial-and-oilseed-crops", "Sesame", "ಎಳ್ಳು", "sesame", "Sesamum(Sesame,Gingelly,Til)", "DS-1", "Traditional oilseed crop suited to low-rainfall regions.", "Kharif & Summer", "Sep - Nov"),
    ("commercial-and-oilseed-crops", "Cotton", "ಹತ್ತಿ", "cotton", "Cotton", "DCH-32 / Bt Hybrid", "Major fibre crop in Raichur, Haveri, Dharwad, and Kalaburagi.", "Kharif", "Nov - Feb"),
    ("commercial-and-oilseed-crops", "Sugarcane", "ಕಬ್ಬು", "sugarcane", "Sugarcane", "Co-86032", "Major commercial crop in Mandya, Belagavi, Bagalkot, and Mysuru.", "Annual", "Nov - Mar"),
    ("commercial-and-oilseed-crops", "Mustard", "ಸಾಸಿವೆ", "mustard", "Mustard", "Pusa Bold", "Oilseed and condiment crop grown in Rabi season.", "Rabi", "Feb - Mar"),
    ("commercial-and-oilseed-crops", "Coffee", "ಕಾಫಿ", "coffee", "Coffee", "Arabica / Robusta", "Estate commercial crop of Chikkamagaluru, Kodagu, and Hassan.", "Winter", "Nov - Feb"),
    ("commercial-and-oilseed-crops", "Tea", "ಚಹಾ", "tea", "Tea", "Assam / Nilgiri Blend", "Plantation leaf crop processed in Western Ghats estates.", "Year-round", "Mar - Nov"),
]

KARNATAKA_MARKETS = [
    ("Kolar APMC", "Karnataka", "Kolar", "Kolar", "APMC Mandi", 13.1362, 78.1291, True),
    ("Binny Mill (F&V), Bangalore", "Karnataka", "Bengaluru Urban", "Bengaluru", "APMC Mandi", 12.9685, 77.5673, True),
    ("Yeshwanthpur APMC", "Karnataka", "Bengaluru Urban", "Bengaluru", "APMC Mandi", 13.0285, 77.5409, True),
    ("Mysuru (Bandipalya) APMC", "Karnataka", "Mysuru", "Mysuru", "APMC Mandi", 12.2591, 76.6458, True),
    ("Hubballi APMC", "Karnataka", "Dharwad", "Hubballi", "APMC Mandi", 15.3647, 75.1240, True),
    ("Belagavi APMC", "Karnataka", "Belagavi", "Belagavi", "APMC Mandi", 15.8497, 74.4977, True),
    ("Davanagere APMC", "Karnataka", "Davanagere", "Davanagere", "APMC Mandi", 14.4644, 75.9218, True),
    ("Hassan APMC", "Karnataka", "Hassan", "Hassan", "APMC Mandi", 13.0033, 76.1004, True),
    ("Mandya APMC", "Karnataka", "Mandya", "Mandya", "APMC Mandi", 12.5218, 76.8951, True),
    ("Shivamogga APMC", "Karnataka", "Shivamogga", "Shivamogga", "APMC Mandi", 13.9299, 75.5681, True),
    ("Kalaburagi APMC", "Karnataka", "Kalaburagi", "Kalaburagi", "APMC Mandi", 17.3297, 76.8343, True),
    ("Tumakuru APMC", "Karnataka", "Tumakuru", "Tumakuru", "APMC Mandi", 13.3379, 77.1173, True),
]


def run_seed(db: Session) -> None:
    manifest = {}
    if MANIFEST_PATH.exists():
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    # 1. Categories
    cat_map = {}
    for c_data in CATEGORIES:
        cat = db.query(CropCategory).filter(CropCategory.slug == c_data["slug"]).first()
        if not cat:
            cat = CropCategory(**c_data)
            db.add(cat)
            db.flush()
        cat_map[c_data["slug"]] = cat.id

    # 2. Crops & Individual Images
    crop_map = {}
    for cat_slug, name, name_kn, slug, agm_name, variety, desc, season, harvest in CROPS_DATA:
        crop = db.query(Crop).filter(Crop.slug == slug).first()
        if not crop:
            crop = Crop(
                category_id=cat_map[cat_slug],
                name=name,
                name_kn=name_kn,
                slug=slug,
                agmarknet_commodity_name=agm_name,
                variety=variety,
                description=desc,
                standard_unit="INR/quintal",
                season=season,
                harvest_months=harvest,
                is_active=True,
            )
            db.add(crop)
            db.flush()
        crop_map[slug] = crop

        # Attach real image from manifest if not already present
        if not crop.images:
            img_info = manifest.get(slug)
            if img_info:
                db.add(
                    CropImage(
                        crop_id=crop.id,
                        image_url=img_info["image_url"],
                        alt_text=f"{name} agricultural produce photograph",
                        source_attribution=img_info.get("source_attribution"),
                        license_info=img_info.get("license_info"),
                        is_primary=True,
                    )
                )

    # 3. Demo Users (hashed passwords, never plaintext)
    admin = db.query(User).filter(User.email == "admin@krishisetu.in").first()
    if not admin:
        admin = User(
            email="admin@krishisetu.in",
            mobile_number="9000000001",
            password_hash=hash_password("Admin@1234"),
            full_name="Dr. Kavitha Rao (Platform Admin)",
            role="admin",
            is_active=True,
            is_verified=True,
            preferred_language="en",
        )
        db.add(admin)

    farmer1 = db.query(User).filter(User.email == "ramesh.farmer@krishisetu.in").first()
    if not farmer1:
        farmer1 = User(
            email="ramesh.farmer@krishisetu.in",
            mobile_number="9845011122",
            password_hash=hash_password("Farmer@1234"),
            full_name="Ramesh Gowda",
            role="farmer",
            is_active=True,
            is_verified=True,
            preferred_language="kn",
        )
        db.add(farmer1)
        db.flush()
        db.add(
            FarmerProfile(
                user_id=farmer1.id,
                state="Karnataka",
                district="Kolar",
                village="Vemagal",
                farm_location="Vemagal Hobli, Kolar Taluk",
                latitude=13.1886,
                longitude=78.0211,
                farm_size_acres=4.5,
                primary_crops="Tomato, Ragi, Potato",
                verification_status="verified",
            )
        )

    farmer2 = db.query(User).filter(User.email == "lakshmi.farmer@krishisetu.in").first()
    if not farmer2:
        farmer2 = User(
            email="lakshmi.farmer@krishisetu.in",
            mobile_number="9845033344",
            password_hash=hash_password("Farmer@1234"),
            full_name="Lakshmi Devi",
            role="farmer",
            is_active=True,
            is_verified=True,
            preferred_language="en",
        )
        db.add(farmer2)
        db.flush()
        db.add(
            FarmerProfile(
                user_id=farmer2.id,
                state="Karnataka",
                district="Mysuru",
                village="Nanjangud",
                farm_location="Nanjangud Road, Mysuru",
                latitude=12.1200,
                longitude=76.6800,
                farm_size_acres=6.0,
                primary_crops="Banana, Turmeric, Rice",
                verification_status="verified",
            )
        )

    buyer1 = db.query(User).filter(User.email == "ananya.buyer@krishisetu.in").first()
    if not buyer1:
        buyer1 = User(
            email="ananya.buyer@krishisetu.in",
            mobile_number="9880055566",
            password_hash=hash_password("Buyer@1234"),
            full_name="Ananya Traders",
            role="buyer",
            is_active=True,
            is_verified=True,
            preferred_language="en",
        )
        db.add(buyer1)
        db.flush()
        db.add(
            BuyerProfile(
                user_id=buyer1.id,
                business_name="Ananya Agro Wholesalers Pvt Ltd",
                business_location="Yeshwanthpur APMC Yard, Bengaluru",
                state="Karnataka",
                district="Bengaluru Urban",
                latitude=13.0285,
                longitude=77.5409,
                buyer_type="wholesaler",
                gst_or_license_no="29AABCA1234F1Z5",
                verification_status="verified",
            )
        )

    # 4. Karnataka Markets
    for name, state, district, taluk, mtype, lat, lon, enam in KARNATAKA_MARKETS:
        exists = (
            db.query(Market)
            .filter(Market.name == name, Market.district == district, Market.state == state)
            .first()
        )
        if not exists:
            db.add(
                Market(
                    name=name,
                    state=state,
                    district=district,
                    taluk_or_city=taluk,
                    market_type=mtype,
                    latitude=lat,
                    longitude=lon,
                    enam_enabled=enam,
                )
            )

    # 5. Official Data Sources (no fake prices seeded!)
    for key, name, url, desc in [
        (
            "data_gov_agmarknet",
            "AGMARKNET via data.gov.in",
            "https://api.data.gov.in/",
            "Official Open Government Data Platform India API for daily AGMARKNET mandi prices.",
        ),
        (
            "official_csv_import",
            "AGMARKNET / Official CSV Import",
            "https://agmarknet.gov.in/",
            "Official AGMARKNET CSV dataset import mechanism.",
        ),
    ]:
        if not db.query(DataSource).filter(DataSource.provider_key == key).first():
            db.add(
                DataSource(
                    name=name,
                    provider_key=key,
                    base_url=url,
                    description=desc,
                    is_official=True,
                    is_active=True,
                )
            )

    db.flush()

    # 6. Demonstration Farmer Listings (marketplace produce lots, distinct from govt prices)
    if db.query(CropListing).count() == 0:
        demo_lots = [
            (
                farmer1,
                crop_map["tomato"],
                "Arka Rakshak Hybrid",
                28.0,
                2250.0,
                "Grade A",
                "Kolar",
                "Vemagal Farm Gate, Kolar",
                13.1886,
                78.0211,
                "SAMPLE DEMO LISTING: Freshly harvested firm red tomatoes packed in 25kg crates.",
            ),
            (
                farmer1,
                crop_map["ragi"],
                "GPU-28 Finger Millet",
                40.0,
                3450.0,
                "Grade A",
                "Kolar",
                "Vemagal Village, Kolar",
                13.1886,
                78.0211,
                "SAMPLE DEMO LISTING: Sun-dried clean ragi grain ready for bulk wholesale pickup.",
            ),
            (
                farmer2,
                crop_map["banana"],
                "Yelakki Bale",
                18.0,
                4200.0,
                "Grade A",
                "Mysuru",
                "Nanjangud Orchard, Mysuru",
                12.1200,
                76.6800,
                "SAMPLE DEMO LISTING: Naturally ripened sweet Yelakki banana bunches.",
            ),
            (
                farmer2,
                crop_map["turmeric"],
                "Chamarajanagar Finger",
                22.0,
                11800.0,
                "Organic Certified",
                "Mysuru",
                "Nanjangud Spice Co-op, Mysuru",
                12.1200,
                76.6800,
                "SAMPLE DEMO LISTING: Cured and polished high-curcumin turmeric fingers.",
            ),
            (
                farmer1,
                crop_map["toor dal"],
                "Kalaburagi GI Tur (Red Gram)",
                35.0,
                6800.0,
                "Grade A",
                "Kalaburagi",
                "Sedam Road Farm Depot, Kalaburagi",
                17.3297,
                76.8343,
                "SAMPLE DEMO LISTING: Machine-cleaned Kalaburagi Toor Dal lot ready for wholesale buyers.",
            ),
            (
                farmer2,
                crop_map["onion"],
                "Bellary Red Onion",
                50.0,
                1950.0,
                "Grade A",
                "Dharwad",
                "Amargol APMC Yard Road, Dharwad",
                15.4589,
                75.0078,
                "SAMPLE DEMO LISTING: Well-cured red onions sorted in 50kg mesh bags.",
            ),
            (
                farmer1,
                crop_map["maize"],
                "Yellow Hybrid Maize",
                60.0,
                2150.0,
                "Grade A",
                "Davanagere",
                "Harihar Road Warehouse, Davanagere",
                14.4644,
                75.9218,
                "SAMPLE DEMO LISTING: Dry feed-grade yellow maize (<13% moisture).",
            ),
        ]
        for f_user, crop_obj, var, qty, price, grade, dist, loc, lat, lon, desc in demo_lots:
            listing = CropListing(
                farmer_id=f_user.id,
                crop_id=crop_obj.id,
                variety=var,
                quantity_quintals=qty,
                available_quantity_quintals=qty,
                expected_price_per_quintal=price,
                quality_grade=grade,
                harvest_date=date.today() - timedelta(days=2),
                state="Karnataka",
                district=dist,
                location_text=loc,
                latitude=lat,
                longitude=lon,
                description=desc,
                status="active",
            )
            db.add(listing)
            db.flush()
            generate_listing_traceability(db, listing, f_user, crop_obj)

        # Sample Group Selling Pool
        pool = GroupSelling(
            creator_farmer_id=farmer1.id,
            crop_id=crop_map["tomato"].id,
            title="Kolar Vemagal Tomato Growers Collective Lot",
            district="Kolar",
            target_quantity_quintals=120.0,
            current_quantity_quintals=45.0,
            asking_price_per_quintal=2180.0,
            harvest_window_end=date.today() + timedelta(days=14),
            description="Combined Grade-A tomato lot from Vemagal smallholders for direct Bengaluru buyers.",
            status="open",
        )
        db.add(pool)
        db.flush()
        db.add(
            GroupSellingMember(
                group_id=pool.id,
                farmer_id=farmer1.id,
                contributed_quantity_quintals=45.0,
                notes="Initial pool contribution",
            )
        )

        # Sample Price Alert
        db.add(
            PriceAlert(
                user_id=farmer1.id,
                crop_id=crop_map["tomato"].id,
                target_price_per_quintal=2400.0,
                condition="above",
                alert_basis="actual_mandi_price",
                is_active=True,
            )
        )

    seed_warehouses(db)
    db.commit()


if __name__ == "__main__":
    with SessionLocal() as session:
        run_seed(session)
        print("Database seeded successfully.")
