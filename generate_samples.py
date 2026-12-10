"""Creates SYNTHETIC sample datasets for the six DataVerse case studies.
The numbers are made up for practice. They are NOT real-world statistics."""
from pathlib import Path
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
BASE = Path(__file__).resolve().parent / "datasets"


def save(df, folder, filename):
    out = BASE / folder
    out.mkdir(parents=True, exist_ok=True)
    df.to_csv(out / filename, index=False)


# 1. Environment: monthly air quality, five fictional cities
rows = []
for city in ["City A", "City B", "City C", "City D", "City E"]:
    base = rng.uniform(40, 120)
    for d in pd.date_range("2023-01-01", "2024-12-01", freq="MS"):
        season = 25 * np.cos((d.month - 1) / 12 * 2 * np.pi)
        pm25 = max(5, base + season + rng.normal(0, 8))
        rows.append({"date": d.strftime("%Y-%m-%d"), "city": city,
                     "pm25": round(pm25, 1),
                     "pm10": round(pm25 * 1.6 + rng.normal(0, 6), 1),
                     "no2": round(max(3, pm25 * 0.45 + rng.normal(0, 4)), 1)})
save(pd.DataFrame(rows), "environment", "air_quality_synthetic.csv")

# 2. Sports: fictional T20 league (team names are made up)
teams = ["Team Alpha", "Team Beta", "Team Gamma", "Team Delta", "Team Epsilon", "Team Zeta"]
venues = ["Venue North", "Venue South", "Venue East", "Venue West"]
rows = []
for season in [2022, 2023, 2024]:
    for m in range(1, 41):
        a, b = rng.choice(teams, 2, replace=False)
        ra = max(60, int(rng.normal(170, 25)))
        rb = max(60, int(rng.normal(170, 25)))
        venue = str(rng.choice(venues))
        rows.append({"season": season, "match_no": m, "team": a, "runs_scored": ra,
                     "wickets_lost": int(rng.integers(2, 11)), "venue": venue, "won": int(ra > rb)})
        rows.append({"season": season, "match_no": m, "team": b, "runs_scored": rb,
                     "wickets_lost": int(rng.integers(2, 11)), "venue": venue, "won": int(rb > ra)})
save(pd.DataFrame(rows), "sports", "t20_matches_synthetic.csv")

# 3. Business: product sales by region
products = {"Laptop Bag": 45, "Wireless Mouse": 25, "Keyboard": 60, "USB Hub": 18, "Webcam": 80}
rows = []
for d in pd.date_range("2023-01-01", "2024-12-01", freq="MS"):
    growth = 1 + 0.02 * ((d.year - 2023) * 12 + d.month)
    for product, price in products.items():
        for region in ["North", "South", "East", "West"]:
            units = int(max(5, rng.normal(100, 25) * growth))
            rows.append({"date": d.strftime("%Y-%m-%d"), "product": product, "region": region,
                         "units_sold": units, "unit_price": price, "revenue": units * price})
save(pd.DataFrame(rows), "business", "product_sales_synthetic.csv")

# 4. Education: student scores (with a few missing values and duplicates on purpose)
n = 300
study = rng.normal(12, 4, n).clip(1, 30)
att = rng.normal(85, 8, n).clip(40, 100)
math = (35 + 2.2 * study + 0.1 * att + rng.normal(0, 8, n)).clip(0, 100).round(1)
science = (math * 0.8 + rng.normal(10, 7, n)).clip(0, 100).round(1)
english = (50 + 0.3 * att + rng.normal(0, 9, n)).clip(0, 100).round(1)
edu = pd.DataFrame({"student_id": [f"S{i:04d}" for i in range(1, n + 1)],
                    "gender": rng.choice(["Female", "Male"], n),
                    "math": math, "science": science, "english": english,
                    "attendance_pct": att.round(1), "study_hours_week": study.round(1)})
edu.loc[rng.choice(n, 10, replace=False), "math"] = np.nan
edu = pd.concat([edu, edu.head(3)], ignore_index=True)
save(edu, "education", "student_performance_synthetic.csv")

# 5. Population: fictional regions, yearly
bases = {"Region North": 12, "Region South": 18, "Region East": 9, "Region West": 14}
growth = {"Region North": 0.010, "Region South": 0.015, "Region East": 0.006, "Region West": 0.012}
rows = []
for region, base in bases.items():
    for year in range(1990, 2025):
        pop = base * (1 + growth[region]) ** (year - 1990) * (1 + rng.normal(0, 0.003))
        rows.append({"year": year, "region": region, "population_millions": round(pop, 2)})
save(pd.DataFrame(rows), "population", "regional_population_synthetic.csv")

# 6. Finance: personal expense transactions for 2024
cats = {"Groceries": (900, 250), "Rent": (12000, 0), "Dining": (350, 150),
        "Transport": (180, 70), "Entertainment": (250, 120), "Utilities": (600, 150)}
rows = []
for m in pd.date_range("2024-01-01", "2024-12-01", freq="MS"):
    for cat, (mu, sd) in cats.items():
        k = 1 if cat == "Rent" else int(rng.integers(2, 6))
        for amt in rng.normal(mu, sd, k).clip(10):
            day = int(rng.integers(0, 28))
            rows.append({"date": (m + pd.Timedelta(days=day)).strftime("%Y-%m-%d"),
                         "category": cat, "amount": round(float(amt), 2),
                         "payment_method": str(rng.choice(["Card", "UPI", "Cash", "Bank Transfer"]))})
save(pd.DataFrame(rows), "finance", "personal_expenses_synthetic.csv")

print("Synthetic sample datasets written to", BASE)
