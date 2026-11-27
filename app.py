import streamlit as st
import pandas as pd

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="RWI MIS Reports",
    page_icon="🌱",
    layout="wide"
)

# --------------------------------------------------
# APPLICATION HEADER
# --------------------------------------------------

st.title("🌱 Natural Farming")
st.caption("Monitoring, Evaluation and Reporting System")

st.divider()

# --------------------------------------------------
# SIDEBAR NAVIGATION
# --------------------------------------------------

st.sidebar.title("RWI Reports")

report = st.sidebar.selectbox(
    "Select Report",
    [
        "Natural Farming (NF)",
        "Fallow Lands",
        "Water Sharing",
        "Capacity Building",
        "Institutions"
    ]
)

st.sidebar.divider()

st.sidebar.info(
    "RWI MIS Reporting System"
)

# --------------------------------------------------
# NATURAL FARMING REPORT
# --------------------------------------------------

if report == "Natural Farming (NF)":

    st.header("Natural Farming – NF Report")

    st.write(
        "Village-wise, crop-wise and NGO-wise "
        "Natural Farming progress."
    )

    # Filters
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        ngo = st.selectbox(
            "Select NGO",
            ["All"]
        )

    with col2:
        block = st.selectbox(
            "Select Block",
            ["All"]
        )

    with col3:
        gp = st.selectbox(
            "Select GP",
            ["All"]
        )

    with col4:
        village = st.selectbox(
            "Select Village",
            ["All"]
        )

    col5, col6 = st.columns(2)

    with col5:
        year = st.selectbox(
            "Select Year",
            ["All"]
        )

    with col6:
        season = st.selectbox(
            "Select Season",
            ["All"]
        )

    st.divider()

    # Report sections
    st.subheader("Village / Crop-wise NF Extent")

    st.info(
        "NF progress data from ODK Central "
        "will be connected in the next steps."
    )

    st.subheader("NF Awareness")

    st.info(
        "Target villages and target farmers "
        "will be connected from Google Sheets."
    )

    st.subheader("NGO-wise NF Adoption")

    st.info(
        "NGO-wise adoption summary will be developed."
    )

    st.subheader("NGO-wise / Project-level Report")

    st.info(
        "Project-level summary will be developed."
    )

    st.subheader("NGO-wise Target vs Progress")

    st.info(
        "Target and progress comparison will be developed."
    )

# --------------------------------------------------
# OTHER REPORTS
# --------------------------------------------------

elif report == "Fallow Lands":

    st.header("Fallow Lands Report")
    st.info("Fallow Lands report will be developed.")

elif report == "Water Sharing":

    st.header("Water Sharing Report")
    st.info("Water Sharing report will be developed.")

elif report == "Capacity Building":

    st.header("Capacity Building Report")
    st.info("Capacity Building report will be developed.")

elif report == "Institutions":

    st.header("Institutions Report")
    st.info("Institutions report will be developed.")

# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "RWI | MIS & Monitoring Reporting System"
)
