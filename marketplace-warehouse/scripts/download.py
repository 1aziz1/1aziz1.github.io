"""Download the public Olist extracts into data/raw (about 64 MB)."""
import time
from pathlib import Path
from urllib.request import urlretrieve

BASE = "https://raw.githubusercontent.com/olist/work-at-olist-data/master/datasets/"
FILES = [f"olist_{t}_dataset.csv" for t in (
    "orders", "order_items", "order_payments", "order_reviews", "customers", "products", "sellers")]
FILES.append("product_category_name_translation.csv")

target = Path(__file__).parent.parent / "data" / "raw"
target.mkdir(parents=True, exist_ok=True)
for name in FILES:
    if not (target / name).exists():
        print("downloading", name)
        for attempt in range(4):            # a short network problem should not stop the build
            try:
                urlretrieve(BASE + name, target / f"{name}.part")
                break
            except OSError:
                if attempt == 3:
                    raise
                time.sleep(5 * 2 ** attempt)
        (target / f"{name}.part").rename(target / name)
