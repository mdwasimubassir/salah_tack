
import streamlit as st
import sqlite3
import pandas as pd
from datetime import date, timedelta

# ---------------- CONFIG ----------------
st.set_page_config(
    page_title="SalahTrack",
    page_icon="🕌",
    layout="wide"
)

DB_NAME = "salahtrack.db"

PRAYERS = ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"]

# ---------------- DATABASE ----------------
def get_connection():
    return sqlite3.connect(DB_NAME)

def initialize_db():
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS prayers (
            prayer_date TEXT,
            prayer_name TEXT,
            prayed INTEGER,
            PRIMARY KEY (prayer_date, prayer_name)
        )
    """)
    conn.commit()
    conn.close()

def get_day_records(selected_date):
    conn = get_connection()

    rows = conn.execute(
        "SELECT prayer_name, prayed FROM prayers WHERE prayer_date = ?",
        (selected_date.isoformat(),)
    ).fetchall()

    conn.close()

    records = {prayer: False for prayer in PRAYERS}

    for prayer, prayed in rows:
        records[prayer] = bool(prayed)

    return records

def save_records(selected_date, records):
    conn = get_connection()

    for prayer, prayed in records.items():
        conn.execute("""
            INSERT INTO prayers (prayer_date, prayer_name, prayed)
            VALUES (?, ?, ?)
            ON CONFLICT(prayer_date, prayer_name)
            DO UPDATE SET prayed = excluded.prayed
        """, (
            selected_date.isoformat(),
            prayer,
            int(prayed)
        ))

    conn.commit()
    conn.close()

def get_history():
    conn = get_connection()
    df = pd.read_sql_query(
        "SELECT prayer_date, prayer_name, prayed FROM prayers ORDER BY prayer_date DESC",
        conn
    )
    conn.close()
    return df

initialize_db()

# ---------------- DESIGN ----------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background: #0c1715;
    color: #f0f7f3;
}

.block-container {
    max-width: 1050px;
    padding-top: 2rem;
}

.hero {
    background: linear-gradient(120deg, #123b30, #17634a);
    padding: 30px;
    border-radius: 20px;
    margin-bottom: 25px;
    border: 1px solid #28785c;
}

.hero h1 {
    color: white;
    font-size: 38px;
    font-weight: 800;
}

.hero p {
    color: #c2e4d5;
}

div[data-testid="stMetric"] {
    background: #152721;
    padding: 18px;
    border: 1px solid #29483b;
    border-radius: 15px;
}

.stButton button {
    border-radius: 10px;
    font-weight: 600;
}

</style>
""", unsafe_allow_html=True)

# ---------------- HEADER ----------------
st.markdown("""
<div class="hero">
    <h1>🕌 SalahTrack</h1>
    <p>Your personal daily prayer journal.</p>
    <p>Consistency, reflection and progress — one day at a time.</p>
</div>
""", unsafe_allow_html=True)

# ---------------- DATE SELECTION ----------------
st.subheader("📅 Select a date")

selected_date = st.date_input(
    "Choose the day you want to track",
    value=date.today(),
    min_value=date(2000, 1, 1),
    max_value=date.today()
)

# Load saved records
records = get_day_records(selected_date)

# ---------------- DAILY TRACKER ----------------
st.subheader("🤲 Daily Salah Record")

st.caption(f"Prayer records for {selected_date.strftime('%d %B %Y')}")

with st.form("prayer_form"):

    updated_records = {}

    col1, col2 = st.columns(2)

    for i, prayer in enumerate(PRAYERS):
        target_col = col1 if i % 2 == 0 else col2

        with target_col:
            updated_records[prayer] = st.checkbox(
                prayer,
                value=records[prayer],
                key=f"{selected_date}_{prayer}"
            )

    st.markdown("---")

    save_clicked = st.form_submit_button(
        "💾 Save Prayer Record",
        use_container_width=True
    )

    if save_clicked:
        save_records(selected_date, updated_records)
        st.success("Your prayer records have been saved!")
        st.rerun()

# ---------------- DAILY SUMMARY ----------------
st.subheader("📊 Daily Summary")

records = get_day_records(selected_date)

completed = sum(records.values())
percentage = (completed / 5) * 100

m1, m2, m3 = st.columns(3)

m1.metric("Completed", f"{completed}/5")
m2.metric("Remaining", f"{5-completed}/5")
m3.metric("Daily Progress", f"{percentage:.0f}%")

st.progress(percentage / 100)

# ---------------- HISTORY ----------------
st.markdown("---")
st.subheader("📖 Prayer History")

history = get_history()

if not history.empty:

    # Convert database rows into a date-wise table
    pivot = history.pivot(
        index="prayer_date",
        columns="prayer_name",
        values="prayed"
    )

    pivot = pivot.reindex(columns=PRAYERS).fillna(0)
    pivot = pivot.sort_index(ascending=False)

    # Display friendly status
    display = pivot.map(
        lambda x: "✅ Prayed" if x == 1 else "— Not recorded"
    )

    st.dataframe(
        display,
        use_container_width=True
    )

    # ---------------- STATISTICS ----------------
    st.markdown("---")
    st.subheader("📈 Your Statistics")

    total_prayers = len(history)
    total_completed = int(history["prayed"].sum())

    s1, s2 = st.columns(2)

    s1.metric("Total Prayer Entries", total_prayers)
    s2.metric("Recorded as Prayed", total_completed)

    prayer_stats = (
        history.groupby("prayer_name")["prayed"]
        .mean()
        .reindex(PRAYERS)
        .fillna(0)
        .mul(100)
        .reset_index()
    )

    prayer_stats.columns = ["Prayer", "Completion (%)"]

    st.bar_chart(
        prayer_stats,
        x="Prayer",
        y="Completion (%)"
    )

else:
    st.info("No prayer records yet. Start tracking your salah today!")

# ---------------- FOOTER ----------------
st.markdown("---")

st.markdown(
    "<center style='color:#86a99a'>"
    "SALAHTRACK • Small consistent steps matter 🕌"
    "</center>",
    unsafe_allow_html=True
)
