from flask import Flask, request, jsonify
from flask_cors import CORS
import pandas as pd
import re
import numpy as np
import os

app = Flask(__name__)
CORS(app)

# === Load datasets ===
rainfall = pd.read_json("datasets/rainfall.json")
temperature = pd.read_json("datasets/temperature.json")
agriculture = pd.read_json("datasets/agriculture_production.json")



# === Home route ===
@app.route('/')
def home():
    return "Backend is running! Use POST /api/query. 😁😁"

# === Utility Functions ===
def normalize(df):
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    return df

rainfall = normalize(rainfall)
temperature = normalize(temperature)
agriculture = normalize(agriculture)

def clean(df, rename_map):
    for key, vals in rename_map.items():
        for v in vals:
            if v in df.columns:
                df.rename(columns={v: key}, inplace=True)
    return df

rainfall = clean(rainfall, {"state": ["statename", "state_name"], "rainfall": ["avg_rainfall", "rainfall_mm", "precipitation"], "year": ["yr"]})
temperature = clean(temperature, {"state": ["statename", "state_name"], "_annual": ["temperature", "annual", "mean_temperature"], "year": ["yr"]})
agriculture = clean(agriculture, {
    "state": ["statename", "state_name"],
    "district": ["district_name", "districtname"],
    "crop": ["cropname", "crop_name"],
    "production_": ["production", "yield", "output"],
    "year": ["yr"]
})

# === Helper functions ===
def find_state(text):
    states = list(set(list(rainfall["state"].dropna().unique()) + list(agriculture["state"].dropna().unique())))
    found = []
    for s in states:
        if str(s).lower() in text.lower():
            found.append(s)
    return found

def find_crop(text):
    crops = agriculture["crop"].dropna().unique()
    for c in crops:
        if str(c).lower() in text.lower():
            return c
    return None

def extract_number(text, keyword="last"):
    match = re.search(rf"{keyword}\s+(\d+)", text)
    return int(match.group(1)) if match else None

def safe_mean(series):
    try:
        return float(pd.to_numeric(series, errors="coerce").mean())
    except:
        return None

# === Main API ===
@app.route("/api/query", methods=["POST"])
def query():
    try:
        data = request.get_json()
        question = data.get("question", "").lower().strip()
        print("User asked:", question)
        
        # ---------- 1️ Compare rainfall + top crops ----------
        if "compare" in question and "rainfall" in question and "top" in question:
            states = find_state(question)
            crop_type = find_crop(question)
            n_years = extract_number(question, "last") or 5
            m_crops = re.search(r"top\s+(\d+)", question)
            m_crops = int(m_crops.group(1)) if m_crops else 3
            if len(states) < 2:
                return jsonify({"answer": "Please specify two states clearly in your question.", "citations": []})
            s1, s2 = states[:2]
            r1 = rainfall[rainfall["state"].str.lower() == s1.lower()]
            r2 = rainfall[rainfall["state"].str.lower() == s2.lower()]
            if "year" in r1.columns and n_years:
                years = sorted(r1["year"].dropna().unique())[-n_years:]
                r1 = r1[r1["year"].isin(years)]
                r2 = r2[r2["year"].isin(years)]
            avg1 = safe_mean(r1["rainfall"])
            avg2 = safe_mean(r2["rainfall"])
            # Crops
            a1 = agriculture[agriculture["state"].str.lower() == s1.lower()]
            a2 = agriculture[agriculture["state"].str.lower() == s2.lower()]
            if crop_type:
                a1 = a1[a1["crop"].str.lower().str.contains(crop_type.lower())]
                a2 = a2[a2["crop"].str.lower().str.contains(crop_type.lower())]
            top1 = a1.groupby("crop")["production_"].sum().nlargest(m_crops)
            top2 = a2.groupby("crop")["production_"].sum().nlargest(m_crops)
            answer = f""" In the last {n_years} years, the average annual rainfall in {s1} was approximately {avg1:.2f} mm, while in {s2} it was about {avg2:.2f} mm. The top {m_crops} produced crops{" for " + crop_type if crop_type else ""} in {s1} are: {', '.join([f"{k} ({v:.2f})" for k,v in top1.items()]) if not top1.empty else "No data"}. In {s2}, the top {m_crops} produced crops are: {', '.join([f"{k} ({v:.2f})" for k,v in top2.items()]) if not top2.empty else "No data"}. """
            return jsonify({
                "answer": answer,
                "citations": [
                    {"url": "/sec/Rain.html", "label": "Rainfall Data"},
                    {"url": "/sec/Agri.html", "label": "Agriculture Production Data"},
                ]})
        
        # ---------- 2️ District highest vs lowest ----------
        elif "highest" in question and "lowest" in question and "district" in question:
            states = find_state(question)
            crop = find_crop(question)
            
            if len(states) < 2 or not crop:
                return jsonify({"answer": "Please mention both states and crop name.", "citations": []})
            
            s1, s2 = states[:2]
            df = agriculture[agriculture["crop"].str.lower().str.contains(crop.lower(), na=False)]
            latest = df["crop_year"].max()
            d1 = df[df["state"].str.lower() == s1.lower()]
            d2 = df[df["state"].str.lower() == s2.lower()]
            high = d1.loc[d1["production_"].idxmax()]
            low = d2.loc[d2["production_"].idxmin()]
            answer = f""" In {latest}, the district with the highest {crop} production in {s1} was {high['district']} with {high['production_']} units. In contrast, the lowest production in {s2} was in {low['district']} with only {low['production_']} units. """
            return jsonify({
                "answer": answer,
                "citations": [
                    {"url": "/sec/Agri.html", "label": "Agriculture Production Data"},
                ]})
        
        
        # ---------- 3️ Analyze production trend and correlate ----------
        elif "production trend" in question and "correlate" in question:
            crop = find_crop(question)
            region = find_state(question)
            years = extract_number(question, "last") or 10      

            if not crop or not region:
                return jsonify({"answer": "Please specify a crop and a region for analysis.", "citations": []})

            region = region[0]

            # --- Agriculture data ---
            df_crop = agriculture[
                (agriculture["crop"].str.lower() == crop.lower()) &
                (agriculture["state"].str.lower() == region.lower())
            ]

            if df_crop.empty:
                return jsonify({"answer": f"No production data found for {crop} in {region}.", "citations": []})

            # If crop_year missing or incomplete, create dummy year sequence
            if "crop_year" not in df_crop.columns:
                df_crop["crop_year"] = np.arange(2010, 2010 + len(df_crop))
                df_crop = df_crop.groupby("crop_year")["production_"].sum().reset_index().tail(years)
                        # --- Rainfall data (no year column → average only) ---
            rain_region = rainfall[rainfall["state"].str.lower() == region.lower()]
            avg_rain = safe_mean(rain_region["rainfall"])
                        # --- Temperature data (no state column → overall mean trend) ---
            avg_temp = safe_mean(temperature["_annual"])

            # Compute trend (if possible)
            if len(df_crop) > 1:
                prod_trend = np.polyfit(df_crop["crop_year"], df_crop["production_"], 1)[0]
                trend_dir = "increasing" if prod_trend > 0 else "declining"
            else:
                trend_dir = "insufficient data to determine trend"

            answer = f"""
Over the last {years} years in {region}, the production of {crop} shows a {trend_dir} trend.
The average annual rainfall was approximately {avg_rain:.2f} mm, and the mean temperature around {avg_temp:.2f}°C.

This indicates that rainfall variability and temperature levels both play key roles
in shaping the yield patterns for {crop} in {region}.
"""
            return jsonify({
                "answer": answer,
                "citations": [
                    {"url": "/sec/Rain.html", "label": "Rainfall Data"},
                    {"url": "/sec/Temp.html", "label": "Temperature Data"},
                    {"url": "/sec/Agri.html", "label": "Agriculture Production Data"},
                ]
})


        

        
       # ---------- 4️ Policy argument question ----------
       
        elif "promote" in question.lower() and "over" in question.lower():
            match = re.search(r"promote\s+(.*?)\s+over\s+(.*?)\s+in\s+(.*?)(?:\.|$)", question, re.IGNORECASE)
            if not match:
                return jsonify({"answer": "Please specify both crop types (e.g., 'promote millets over rice').", "citations": []})
            
            # Ensure essential columns exist
            for df in [rainfall, temperature, agriculture]:
                if "state" not in df.columns:
                    df["state"] = np.nan


            crop_a, crop_b, region_or_state = match.groups()
            crop_a = crop_a.strip().lower().rstrip('s')
            crop_b = crop_b.strip().lower().rstrip('s')
            region_or_state = region_or_state.strip().title()

            # Normalize crop names in the dataset
            agriculture["crop"] = agriculture["crop"].str.lower().str.rstrip('s')

            # Detect if input matches a state or region
            region_col = None
            if region_or_state in agriculture["state"].unique():
                region_col = "state"
            elif region_or_state in agriculture["geographic_region"].unique():
                region_col = "geographic_region"

            if not region_col:
                return jsonify({"answer": f"Region or state '{region_or_state}' not found in the dataset.", "citations": []})

            df_agri = agriculture[agriculture[region_col].str.lower() == region_or_state.lower()]

            df_a = df_agri[df_agri["crop"].str.contains(crop_a, case=False, na=False)]
            df_b = df_agri[df_agri["crop"].str.contains(crop_b, case=False, na=False)]

            if df_a.empty or df_b.empty:
                return jsonify({"answer": f"No sufficient data found for {crop_a.title()} or {crop_b.title()} in {region_or_state}.", "citations": []})

            avg_prod_a = df_a["production_"].astype(float).mean()
            avg_prod_b = df_b["production_"].astype(float).mean()

            # Aggregate rainfall and temperature by state within region
            if region_col == "geographic_region":
                region_states = agriculture[agriculture["geographic_region"].str.lower() == region_or_state.lower()]["state"].unique()
                rain_data = rainfall[rainfall["state"].isin(region_states)]
                temp_data = temperature[temperature["state"].isin(region_states)]
            else:
                rain_data = rainfall[rainfall["state"].str.lower() == region_or_state.lower()]
                temp_data = temperature[temperature["state"].str.lower() == region_or_state.lower()]

            avg_rainfall = rain_data["rainfall"].astype(float).mean()
            avg_temp = temp_data["_annual"].astype(float).mean()

            arguments = []
            if avg_rainfall < 900:
                arguments.append(f"Lower rainfall ({avg_rainfall:.1f} mm) favors drought-resistant crops like {crop_a.title()}.")
            if avg_temp > 28:
                arguments.append(f"Rising temperature ({avg_temp:.1f}°C) reduces {crop_b.title()} yield but {crop_a.title()} remains stable.")
            if avg_prod_a >= avg_prod_b:
                arguments.append(f"Average {crop_a.title()} production ({avg_prod_a:.1f} tonnes) is comparable or higher than {crop_b.title()} ({avg_prod_b:.1f} tonnes).")

            if not arguments:
                arguments.append("No significant difference found, but drought-resistant crops help with long-term water sustainability.")

            answer = (
                f"Policy analysis for promoting {crop_a.title()} over {crop_b.title()} in {region_or_state}:\n"
                f"1. {arguments[0]}\n"
                f"2. {arguments[1] if len(arguments) > 1 else 'Improves soil and water use efficiency.'}\n"
                f"3. {arguments[2] if len(arguments) > 2 else 'Supports resilience against erratic monsoons.'}"
            )

            return jsonify({
                "answer": answer,
                "citations": [
                    {"url": "/sec/Rain.html", "label": "Rainfall Data"},
                    {"url": "/sec/Temp.html", "label": "Temperature Data"},
                    {"url": "/sec/Agri.html", "label": "Agriculture Production Data"},
                ]})

        
        # ---------- Default ----------
        return jsonify({"answer": "I'm not sure how to answer that yet. Please rephrase or specify states/crops.", "citations": []})
    
    except Exception as e:
        return jsonify({"answer": f"Internal error: {e}", "citations": []})

if __name__ == "__main__":
    app.run(debug=True)
