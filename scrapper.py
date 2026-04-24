# install dependency (only needed once in notebook environments)

import requests
import pandas as pd
from bs4 import BeautifulSoup
from supabase import create_client
from datetime import datetime

# -----------------------
# CONFIG
# -----------------------
URL = "https://webscraper.io/test-sites/e-commerce/allinone/computers/laptops"

import os

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_KEY"]


# -----------------------
# SCRAPE
# -----------------------
response = requests.get(URL, timeout=20)
response.encoding = "utf-8"
soup = BeautifulSoup(response.text, "html.parser")

data = []

for item in soup.select(".thumbnail"):
    
    # title
    title_tag = item.select_one(".title")
    title = title_tag.get("title") if title_tag else None

    # price
    price_tag = item.select_one(".price")
    price_text = price_tag.get_text(strip=True) if price_tag else None
    
    price_usd = None
    if price_text:
        price_usd = float(price_text.replace("$", "").strip())

    # description
    desc_tag = item.select_one(".description")
    description = desc_tag.get_text(strip=True) if desc_tag else None

    # rating (stored in data-rating)
    rating = None

    # 1. Try data-rating attribute
    rating_tag = item.select_one(".ratings p")
    if rating_tag and rating_tag.has_attr("data-rating"):
        rating = int(rating_tag["data-rating"])

    # 2. Fallback: extract from visible text (very reliable for this site)
    if rating is None:
        text = item.get_text(" ", strip=True)
        import re
        match = re.search(r"(\d)\s*reviews", text)
        if match:
            rating = int(match.group(1))

    # 3. Final fallback
    if rating is None:
        rating = 0

    data.append({
        "name": title,
        "price_usd": price_usd,
        "price_text": price_text,
        "description": description,
        "rating": rating
    })

df = pd.DataFrame(data)

# -----------------------
# CLEAN / VALIDATE
# -----------------------
print("Missing values:\n", df.isnull().sum())
print(f"Rows scraped: {len(df)}")

# fill missing rating if needed
# df["rating"] = df["rating"].fillna("Unknown")

# -----------------------
# UPLOAD TO SUPABASE
# -----------------------
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

scrape_time = datetime.now().isoformat()

rows_to_insert = []

for _, row in df.iterrows():
    rows_to_insert.append({
        "name": str(row["name"]),
        "price_usd": float(row["price_usd"] or 0),
        "rating": str(row["rating"]),
        "scraped_at": scrape_time,
    })

# insert into table "scraper"
result = supabase.table("scraper").insert(rows_to_insert).execute()

print(f"✅ Inserted {len(rows_to_insert)} rows into Supabase")

# preview
#df.head()SSSS
