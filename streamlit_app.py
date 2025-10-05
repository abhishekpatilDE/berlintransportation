# streamlit_app.py
import streamlit as st
import requests
import pandas as pd
import pydeck as pdk
import altair as alt
from datetime import datetime, timezone
import urllib.parse

API_BASE = "https://v6.vbb.transport.rest"

st.set_page_config(page_title="Berlin Live Departures", layout="wide")
st.title("Berlin Live Departures — VBB Dashboard")

st.markdown("""
Search for a station, view upcoming departures with delays, explore an interactive map,
and analyze transport frequencies. Data is provided in real time from the VBB transport API.
""")

# Sidebar
with st.sidebar:
    st.header("Controls")
    station_query = st.text_input("Search station", value="Alexanderplatz")
    results_count = st.slider("Number of departures", min_value=5, max_value=30, value=10)
    refresh = st.button("Refresh data")


# API helpers
def search_stops(query, max_results=8):
    q = urllib.parse.quote(query)
    url = f"{API_BASE}/locations?poi=false&addresses=false&query={q}&results={max_results}"
    r = requests.get(url, timeout=10)
    r.raise_for_status()
    return r.json()


def get_departures(stop_id, results=10):
    url = f"{API_BASE}/stops/{urllib.parse.quote(str(stop_id))}/departures?results={results}"
    r = requests.get(url, timeout=10)
    r.raise_for_status()
    return r.json()


# Main logic
if station_query:
    try:
        stops = search_stops(station_query, max_results=8)
    except Exception as e:
        st.error(f"Search failed: {e}")
        st.stop()

    if not stops:
        st.info("No stops found. Try a different query.")
        st.stop()

    # let user pick stop
    stop_choices = []
    for s in stops:
        name = s.get("name")
        loc = s.get("location") or {}
        lat = loc.get("latitude")
        lon = loc.get("longitude")
        label = f"{name} — {s.get('id')}"
        if lat and lon:
            label += f" ({lat:.5f}, {lon:.5f})"
        stop_choices.append((label, s))

    choice_labels = [c[0] for c in stop_choices]
    sel_index = st.selectbox("Select stop", options=list(range(len(choice_labels))),
                             format_func=lambda i: choice_labels[i])
    selected = stop_choices[sel_index][1]
    stop_id = selected["id"]
    stop_name = selected["name"]
    stop_loc = selected.get("location", {})
    stop_lat = stop_loc.get("latitude")
    stop_lon = stop_loc.get("longitude")

    st.subheader(f"Departures for: {stop_name}")

    # fetch departures
    try:
        departures = get_departures(stop_id, results=results_count)
    except Exception as e:
        st.error(f"Failed to fetch departures: {e}")
        st.stop()

    # parse safely
    rows = []
    now = datetime.now(timezone.utc)
    for d in departures:
        if not isinstance(d, dict):
            continue  # skip if it's not a dictionary

        planned = d
