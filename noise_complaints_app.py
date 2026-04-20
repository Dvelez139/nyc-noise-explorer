"""
Daniel Velez
CS230-1
NYC 311 Noise Complaints (Dec 24, 2025 – Jan 2, 2026)

Description:
    This app looks at NYC's 311 noise complaint data from the Christmas to New Years holiday period.
    Users can filter by borough, complaint type, and date range to see trends, charts, a complaint map, and a pivot table breaking down noise patterns across the five boroughs.

References:
    - Streamlit docs: https://docs.streamlit.io
    - PyDeck docs: https://deckgl.readthedocs.io
    - Pandas docs: https://pandas.pydata.org/docs/
"""

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pydeck as pdk

# ─── Constants ───────────────────────────────────────────────
DATA_FILE     = "311_Noise_Complaints_20260403.xlsx"
COMPLAINT_COL = "Problem (formerly Complaint Type)"
DETAIL_COL    = "Problem Detail (formerly Descriptor)"
CREATED_COL   = "Created Date"
BOROUGH_COL   = "Borough"
STREET_COL    = "Street Name"
STATUS_COL    = "Status"
LOCATION_COL  = "Location Type"

BOROUGH_COLORS = {
    "MANHATTAN":     "#E63946",
    "BROOKLYN":      "#2A9D8F",
    "QUEENS":        "#E9C46A",
    "BRONX":         "#F4A261",
    "STATEN ISLAND": "#6A4C93",
}

BOROUGH_RGB = {
    "MANHATTAN":     [230, 57,  70],
    "BROOKLYN":      [42,  157, 143],
    "QUEENS":        [233, 196, 106],
    "BRONX":         [244, 162, 97],
    "STATEN ISLAND": [106, 76,  147],
}

# ─── Data Loading ────────────────────────────────────────────

@st.cache_data
def load_data(filepath):
    df = pd.read_excel(filepath)
    df[CREATED_COL] = pd.to_datetime(df[CREATED_COL], errors="coerce")

    # Derive helpful columns  #[COLUMNS]
    df["Date"]      = df[CREATED_COL].dt.date
    df["Hour"]      = df[CREATED_COL].dt.hour
    df["DayOfWeek"] = df[CREATED_COL].dt.day_name()

    df = df.dropna(subset=["Latitude", "Longitude"])
    df[BOROUGH_COL] = df[BOROUGH_COL].str.strip().str.upper()
    return df

# ─── Filter Functions ────────────────────────────────────────

def filter_by_borough(df, boroughs):
    """Filter to selected boroughs only.  #[FILTER1]"""
    if not boroughs:
        return df
    return df[df[BOROUGH_COL].isin(boroughs)]


def filter_by_type_and_borough(df, complaint_types, boroughs):
    """Filter by complaint type AND borough.  #[FILTER2]"""
    mask = pd.Series([True] * len(df), index=df.index)
    if complaint_types:
        mask = mask & df[COMPLAINT_COL].isin(complaint_types)
    if boroughs:
        mask = mask & df[BOROUGH_COL].isin(boroughs)
    return df[mask]

# ─── Analytics Functions ─────────────────────────────────────

def get_borough_counts(df, ascending=False):
    """Count complaints per borough, sorted.  #[SORT]  #[FUNC2P]  #[FUNCRETURN2]"""
    counts = (df.groupby(BOROUGH_COL)
                .size()
                .reset_index(name="Complaints")
                .sort_values("Complaints", ascending=ascending))
    return counts


def get_top_streets(df, n=10):
    """Return top n streets by complaint count.  #[FUNCRETURN2]"""
    counts = (df[df[STREET_COL].notna()]
              .groupby(STREET_COL)
              .size()
              .reset_index(name="Complaints")
              .sort_values("Complaints", ascending=False)
              .head(n))
    return counts


def get_pivot_table(df):
    """Pivot table: complaint type x borough.  #[PIVOTTABLE]"""
    pivot = pd.pivot_table(
        df,
        values="Unique Key",
        index=COMPLAINT_COL,
        columns=BOROUGH_COL,
        aggfunc="count",
        fill_value=0,
    )
    return pivot


def get_stats(df):
    """Return a dict of key summary stats.  #[DICTMETHOD]  #[MAXMIN]"""
    counts = df[BOROUGH_COL].value_counts()
    stats = {}
    stats["total"]       = int(counts.sum())
    stats["max_borough"] = counts.idxmax()
    stats["max_count"]   = int(counts.max())
    stats["min_borough"] = counts.idxmin()
    stats["min_count"]   = int(counts.min())
    stats.update({"data_range": f"{df['Date'].min()} to {df['Date'].max()}"})  # #[DICTMETHOD]
    return stats


def get_borough_color_list(boroughs):
    """List of hex colors matching each borough.  #[LISTCOMP]"""
    return [BOROUGH_COLORS.get(b, "#AAAAAA") for b in boroughs]  # list comprehension


def get_borough_color(borough):
    """Return the RGB color for a borough by iterating the dict.  #[ITERLOOP]"""
    for name, color in BOROUGH_RGB.items():
        if name == borough:
            return color
    return [170, 170, 170]


def format_thousands(x, pos):
    """Axis tick formatter for thousand-separated numbers."""
    return f"{int(x):,}"

# ─── Chart Functions ─────────────────────────────────────────

def chart_borough_bar(df):
    """Horizontal bar chart of complaints by borough.  #[CHART1]"""
    counts = get_borough_counts(df, ascending=True)  #[FUNCCALL2]
    colors = get_borough_color_list(list(counts[BOROUGH_COL]))

    fig, ax = plt.subplots(figsize=(8, 4))
    bars = ax.barh(counts[BOROUGH_COL], counts["Complaints"],
                   color=colors, edgecolor="white")

    for bar, val in zip(bars, counts["Complaints"]):
        ax.text(bar.get_width() + 20, bar.get_y() + bar.get_height() / 2,
                f"{val:,}", va="center", fontsize=9)

    ax.set_xlabel("Complaints")
    ax.set_title("Noise Complaints by Borough", fontsize=13, fontweight="bold")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(format_thousands))
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig


def chart_hourly_line(df):
    """Line chart of complaints by hour of day.  #[CHART2]"""
    hourly = df.groupby("Hour").size().reset_index(name="Complaints")

    peak_idx  = hourly["Complaints"].idxmax()
    peak_hour = int(hourly.loc[peak_idx, "Hour"])
    peak_val  = int(hourly.loc[peak_idx, "Complaints"])

    fig, ax = plt.subplots(figsize=(9, 4))
    ax.plot(hourly["Hour"], hourly["Complaints"],
            color="#E63946", linewidth=2.5, marker="o", markersize=5)
    ax.fill_between(hourly["Hour"], hourly["Complaints"], alpha=0.15, color="#E63946")

    ax.annotate(
        f"Peak: {peak_val:,} at {peak_hour}:00",
        xy=(peak_hour, peak_val),
        xytext=(peak_hour + 2, peak_val - 120),
        arrowprops=dict(arrowstyle="->", color="#555"),
        fontsize=9,
    )

    ax.set_xticks(range(0, 24))
    ax.set_xticklabels([f"{h}:00" for h in range(24)], rotation=45, fontsize=7)
    ax.set_xlabel("Hour of Day")
    ax.set_ylabel("Complaints")
    ax.set_title("Complaints by Hour of Day", fontsize=13, fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig


def chart_daily_trend(df):
    """Line chart of daily complaint volume."""
    daily = df.groupby("Date").size().reset_index(name="Complaints")

    fig, ax = plt.subplots(figsize=(9, 4))
    ax.plot(daily["Date"], daily["Complaints"],
            color="#2A9D8F", linewidth=2, marker="o", markersize=6)
    ax.fill_between(daily["Date"], daily["Complaints"], alpha=0.15, color="#2A9D8F")
    ax.set_xlabel("Date")
    ax.set_ylabel("Complaints")
    ax.set_title("Daily Complaint Volume", fontsize=13, fontweight="bold")
    plt.xticks(rotation=30, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig


def chart_type_pie(df):
    """Pie chart of complaint type breakdown."""
    counts = df[COMPLAINT_COL].value_counts()

    fig, ax = plt.subplots(figsize=(7, 5))
    ax.pie(
        counts.values,
        labels=counts.index,
        autopct="%1.1f%%",
        colors=plt.cm.Set2.colors,
        startangle=140,
        pctdistance=0.82,
    )
    ax.set_title("Complaint Type Breakdown", fontsize=13, fontweight="bold")
    fig.tight_layout()
    return fig

# ─── Map  #[MAP] ─────────────────────────────────────────────

def build_map(df):
    """PyDeck scatter map colored by borough with hover tooltips.  #[MAP]"""
    map_df = df[["Latitude", "Longitude", BOROUGH_COL,
                 COMPLAINT_COL, DETAIL_COL]].copy()
    map_df = map_df.rename(columns={"Latitude": "lat", "Longitude": "lon"})
    map_df["color"] = map_df[BOROUGH_COL].apply(get_borough_color)

    layer = pdk.Layer(
        "ScatterplotLayer",
        data=map_df,
        get_position="[lon, lat]",
        get_color="color",
        get_radius=80,
        pickable=True,
        opacity=0.7,
    )

    view = pdk.ViewState(latitude=40.730, longitude=-73.935, zoom=10)

    return pdk.Deck(
        layers=[layer],
        initial_view_state=view,
        tooltip={
            "html": f"<b>{{{BOROUGH_COL}}}</b><br/>{{{COMPLAINT_COL}}}<br/><i>{{{DETAIL_COL}}}</i>",
            "style": {"backgroundColor": "#1e1e1e", "color": "white", "padding": "6px"},
        },
        map_style="mapbox://styles/mapbox/light-v10",
    )

# ─── Pages ───────────────────────────────────────────────────

def page_overview(df):
    st.header("📊 Overview")
    stats = get_stats(df)   #[FUNCCALL2]

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Complaints", f"{stats['total']:,}")
    c2.metric("Loudest Borough",  stats["max_borough"], f"{stats['max_count']:,}")
    c3.metric("Quietest Borough", stats["min_borough"], f"{stats['min_count']:,}")

    st.divider()

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("By Borough")
        st.pyplot(chart_borough_bar(df))
    with col2:
        st.subheader("By Type")
        st.pyplot(chart_type_pie(df))

    st.divider()

    n = st.slider("Top Number of loudest streets", 5, 20, 10)   #[ST2]
    st.subheader(f"Top {n} Loudest Streets")
    st.dataframe(get_top_streets(df, n).reset_index(drop=True), use_container_width=True, hide_index=True)


def page_trends(df):
    st.header("📈 Trends")
    st.subheader("Daily Volume")
    st.pyplot(chart_daily_trend(df))

    st.divider()

    st.subheader("By Hour of Day")
    st.pyplot(chart_hourly_line(df))

    st.divider()

    st.subheader("By Day of Week")
    order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
    dow   = df["DayOfWeek"].value_counts().reindex(order).fillna(0)

    fig, ax = plt.subplots(figsize=(8, 3.5))
    ax.bar(dow.index, dow.values, color="#6A4C93", edgecolor="white")
    ax.set_ylabel("Complaints")
    ax.set_title("Complaints by Day of Week", fontsize=13, fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    plt.xticks(rotation=20)
    fig.tight_layout()
    st.pyplot(fig)


def page_map(df):
    st.header("🗺️ Complaint Map")
    st.markdown("Each dot is one complaint. Hover to see details. Colors = borough.")

    cols = st.columns(len(BOROUGH_COLORS))
    for col, (borough, color) in zip(cols, BOROUGH_COLORS.items()):
        col.markdown(f"<span style='color:{color}; font-size:18px;'>●</span> {borough.title()}",
                     unsafe_allow_html=True)

    st.pydeck_chart(build_map(df))
    st.caption(f"Showing {len(df):,} complaints with valid coordinates.")


def page_explorer(df):
    st.header("🔍 Data Explorer")

    col1, col2 = st.columns(2)
    with col1:
        sel_boroughs = st.multiselect(   #[ST1]
            "Borough(s)",
            options=sorted(df[BOROUGH_COL].unique()),
            default=sorted(df[BOROUGH_COL].unique()),
        )
    with col2:
        sel_types = st.multiselect(   #[ST1]
            "Complaint Type(s)",
            options=sorted(df[COMPLAINT_COL].unique()),
            default=sorted(df[COMPLAINT_COL].unique()),
        )

    filtered = filter_by_type_and_borough(df, sel_types, sel_boroughs)
    st.info(f"{len(filtered):,} complaints match your filters.")

    st.divider()

    st.subheader("Pivot Table: Type x Borough")
    st.dataframe(get_pivot_table(filtered), use_container_width=True)

    st.divider()

    st.subheader("Raw Data")
    sort_col  = st.selectbox("Sort by", [BOROUGH_COL, COMPLAINT_COL, "Hour", "Date", STATUS_COL])  #[ST1]
    ascending = st.radio("Direction", ["Ascending", "Descending"], horizontal=True) == "Ascending"

    show_cols = [BOROUGH_COL, COMPLAINT_COL, DETAIL_COL, "Date", "Hour", STATUS_COL]
    out = filtered[show_cols].sort_values(sort_col, ascending=ascending)  #[SORT]
    st.dataframe(out.reset_index(drop=True), use_container_width=True, height=400)

# ─── Main ────────────────────────────────────────────────────

def main():
    st.set_page_config(page_title="NYC Noise Explorer", page_icon="🔊", layout="wide")

    # Sidebar  #[ST3]
    st.sidebar.title("🔊 NYC Noise Explorer")
    st.sidebar.markdown("**CS-230 Final Project**")
    st.sidebar.divider()

    page = st.sidebar.radio("Navigate",
                            ["📊 Overview", "📈 Trends", "🗺️ Map", "🔍 Data Explorer"])

    df_full = load_data(DATA_FILE)

    st.sidebar.divider()
    st.sidebar.subheader("🗓️ Date Range")
    date_range = st.sidebar.date_input(   #[ST2]
        "Filter by date",
        value=(df_full["Date"].min(), df_full["Date"].max()),
        min_value=df_full["Date"].min(),
        max_value=df_full["Date"].max(),
    )

    # Apply global date filter  #[FILTER1]
    if len(date_range) == 2:
        start, end = date_range
        df = df_full[(df_full["Date"] >= start) & (df_full["Date"] <= end)]
    else:
        df = df_full

    st.sidebar.markdown(f"**{len(df):,}** complaints in range")

    st.title("🔊 NYC 311 Noise Complaint Explorer")
    st.caption("CS-230 Final Project · Dec 24, 2025 – Jan 2, 2026")

    if page == "📊 Overview":
        page_overview(df)
    elif page == "📈 Trends":
        page_trends(df)
    elif page == "🗺️ Map":
        page_map(df)
    elif page == "🔍 Data Explorer":
        page_explorer(df)


if __name__ == "__main__":
    main()
