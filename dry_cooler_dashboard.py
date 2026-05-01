import streamlit as st
import requests
import csv
import os
from datetime import datetime
import time

st.set_page_config(page_title="Sydney Dry Cooler", layout="wide")
st.title("🌡️ 1.4 MW Dry Cooler Live Dashboard")
st.subheader("14 × 100 kW Coils • 2 × SynRM Fans + Water Pump")

# Log file setup
LOG_FILE = "dry_cooler_log.csv"
if not os.path.exists(LOG_FILE):
    with open(LOG_FILE, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["Timestamp", "Ambient_Temp", "Return_Temp", "Supply_Temp", 
                        "Heat_Rejection_kW", "Fan_Power_kW", "Pump_Power_kW", 
                        "Total_Power_kW", "COP", "Airflow_m3h", "Fan_Speed_pct"])

def get_sydney_temp():
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        url = "http://www.bom.gov.au/fwo/IDN60801/IDN60801.94768.json"
        data = requests.get(url, headers=headers, timeout=15).json()
        temp = data['observations']['data'][0]['air_temp']
        return float(temp), "BOM Observatory Hill"
    except:
        try:
            url = "https://api.open-meteo.com/v1/forecast?latitude=-33.86&longitude=151.21&current=temperature_2m"
            temp = requests.get(url, timeout=10).json()['current']['temperature_2m']
            return float(temp), "Open-Meteo (fallback)"
        except:
            return 22.0, "Default"

ambient, source = get_sydney_temp()

def calculate_performance(ambient):
    water_return = 34.0
    base_airflow = 294000
    required_airflow = base_airflow * (8 / max(5, water_return - ambient)) * 0.97
    fan_speed_pct = min(98, max(35, (required_airflow / 310000) * 90))
    
    total_fan_power = 2 * (fan_speed_pct / 90)**3 * 48      # kW
    pump_power = 24.5                                       # kW (estimated)
    
    water_supply = 26.0 - (23 - ambient) * 0.28
    heat_rejection = 42 * 4.186 * (water_return - water_supply)
    
    total_power = total_fan_power + pump_power
    cop = heat_rejection / total_power if total_power > 0 else 0

    # Logging
    with open(LOG_FILE, 'a', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            ambient, water_return, round(water_supply, 2),
            round(heat_rejection, 1),
            round(total_fan_power, 1),
            round(pump_power, 1),
            round(total_power, 1),
            round(cop, 2),
            int(required_airflow),
            round(fan_speed_pct, 1)
        ])

    return {
        "ambient": round(ambient, 1),
        "water_return": water_return,
        "water_supply": round(water_supply, 2),
        "heat_rejection": round(heat_rejection, 1),
        "fan_power": round(total_fan_power, 1),
        "pump_power": round(pump_power, 1),
        "total_power": round(total_power, 1),
        "cop": round(cop, 2),
        "airflow": int(required_airflow),
        "fan_speed": round(fan_speed_pct, 1),
        "source": source
    }

perf = calculate_performance(ambient)

# ================== DISPLAY ==================
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Sydney Ambient", f"{perf['ambient']} °C", perf['source'])
with col2:
    st.metric("Water Return", f"{perf['water_return']} °C", "Fixed")
with col3:
    st.metric("Water Supply", f"{perf['water_supply']} °C", "Target 26°C")
with col4:
    st.metric("**Heat Rejection**", f"{perf['heat_rejection']} kW")

st.divider()

# Power Section
colA, colB, colC, colD = st.columns(4)
with colA:
    st.metric("**Fan Power** (2 fans)", f"{perf['fan_power']} kW")
with colB:
    st.metric("**Pump Power**", f"{perf['pump_power']} kW")
with colC:
    st.metric("**Total Power**", f"{perf['total_power']} kW")
with colD:
    st.metric("**COP**", f"{perf['cop']}")

st.progress(perf['fan_speed']/100, text=f"Fan Speed: {perf['fan_speed']}%")

st.metric("**Total Airflow**", f"{perf['airflow']:,} m³/h")

st.caption(f"Last updated: {datetime.now().strftime('%H:%M:%S')} | Data being logged to dry_cooler_log.csv")

time.sleep(60)
st.rerun()
