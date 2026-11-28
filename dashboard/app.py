import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT / "pipeline"))

from load import get_connection  # noqa: E402

ANALYSIS_DIR = PROJECT_ROOT / "sql" / "analysis"
BAR_COLOR = "#257de0"


@st.cache_data(ttl=600)
def run_query(sql):
    """Run a SQL query and return the result as a DataFrame."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            columns = [col.name for col in cur.description]
            return pd.DataFrame(cur.fetchall(), columns=columns)


def run_sql_file(name):
    """Run one of the saved queries in sql/analysis/."""
    return run_query((ANALYSIS_DIR / name).read_text(encoding="utf-8"))


st.set_page_config(page_title="Long Beach 311 Requests", layout="wide")
st.title("Long Beach 311 Service Requests")
st.caption("Data: Go Long Beach Service Requests, City of Long Beach (CC BY 4.0)")

# --- Headline numbers ---
summary = run_query("""
    SELECT
        count(*)                        AS total_requests,
        count(*) FILTER (WHERE is_open) AS open_requests,
        count(*) FILTER (WHERE is_open AND created_at < now() - interval '365 days') AS open_over_1_year,
        max(created_at)                 AS newest_request
    FROM marts.fct_service_requests
""").iloc[0]

share_old = summary["open_over_1_year"] / summary["open_requests"]
newest = summary["newest_request"].tz_convert("America/Los_Angeles")

col1, col2, col3 = st.columns(3)
col1.metric("Total requests", f"{summary['total_requests']:,}")
col2.metric("Open requests", f"{summary['open_requests']:,}")
col3.metric("Open requests older than 1 year", f"{share_old:.0%}")
st.caption(f"Newest request in the data: {newest:%Y-%m-%d %I:%M %p} Pacific time")

# --- Time to close by type ---
st.subheader("How long requests take to close")
st.write(
    "Median days from submitted to closed, for Closed and Closed Referred requests. "
    "E-Scooter shows 0 because those reports are closed and referred almost immediately."
)

by_type = run_sql_file("01_time_to_close_by_type.sql")
by_type["median_days"] = by_type["median_hours"].astype(float) / 24
by_type["avg_days"] = by_type["avg_hours"].astype(float) / 24

type_chart = (
    alt.Chart(by_type)
    .mark_bar(color=BAR_COLOR, cornerRadiusEnd=4)
    .encode(
        x=alt.X("median_days:Q", title="Median days to close", axis=alt.Axis(tickCount=8)),
        y=alt.Y("request_type:N", sort="x", title=None, axis=alt.Axis(labelLimit=320)),
        tooltip=[
            alt.Tooltip("request_type:N", title="Type"),
            alt.Tooltip("resolved_requests:Q", title="Resolved requests", format=","),
            alt.Tooltip("median_days:Q", title="Median days", format=".1f"),
            alt.Tooltip("avg_days:Q", title="Average days", format=".1f"),
        ],
    )
    .properties(height=alt.Step(22))
)
st.altair_chart(type_chart)
with st.expander("See the numbers"):
    st.dataframe(by_type[["request_type", "resolved_requests", "median_days", "avg_days"]], hide_index=True)

# --- Open backlog by age ---
st.subheader("How old the open requests are")
st.write("Open means status New or In Progress.")

backlog = run_sql_file("02_open_backlog_by_age.sql")
backlog["age"] = backlog["age_bucket"].str[3:]

backlog_chart = (
    alt.Chart(backlog)
    .mark_bar(color=BAR_COLOR, cornerRadiusEnd=4)
    .encode(
        x=alt.X("age:N", sort=None, title="Time since the request was submitted", axis=alt.Axis(labelAngle=0)),
        y=alt.Y("open_requests:Q", title="Open requests"),
        tooltip=[
            alt.Tooltip("age:N", title="Age"),
            alt.Tooltip("open_requests:Q", title="Open requests", format=","),
        ],
    )
)
st.altair_chart(backlog_chart)
with st.expander("See the numbers"):
    st.dataframe(backlog[["age", "open_requests"]], hide_index=True)

# --- Council districts ---
st.subheader("Council districts")
st.write(
    "About a third of CD 1's requests are E-Scooter reports, which close almost instantly. "
    "The median chart leaves out E-Scooter requests so districts can be compared more fairly."
)

districts = run_sql_file("03_requests_by_district.sql")
districts["median_days"] = districts["median_hours_without_scooters"].astype(float) / 24

left, right = st.columns(2)
with left:
    requests_chart = (
        alt.Chart(districts, title="Total requests")
        .mark_bar(color=BAR_COLOR, cornerRadiusEnd=4)
        .encode(
            x=alt.X("council_district:N", title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("total_requests:Q", title="Requests"),
            tooltip=[
                alt.Tooltip("council_district:N", title="District"),
                alt.Tooltip("total_requests:Q", title="Total requests", format=","),
                alt.Tooltip("open_requests:Q", title="Open requests", format=","),
            ],
        )
    )
    st.altair_chart(requests_chart)
with right:
    median_chart = (
        alt.Chart(districts, title="Median days to close, excluding E-Scooter")
        .mark_bar(color=BAR_COLOR, cornerRadiusEnd=4)
        .encode(
            x=alt.X("council_district:N", title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("median_days:Q", title="Median days"),
            tooltip=[
                alt.Tooltip("council_district:N", title="District"),
                alt.Tooltip("median_days:Q", title="Median days", format=".1f"),
            ],
        )
    )
    st.altair_chart(median_chart)
with st.expander("See the numbers"):
    st.dataframe(
        districts[["council_district", "total_requests", "open_requests",
                   "median_hours_to_close", "median_hours_without_scooters"]],
        hide_index=True,
    )