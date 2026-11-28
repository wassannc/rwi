import streamlit as st
import pandas as pd
import gspread
from google.oauth2.service_account import Credentials

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="RWI MIS Reports",
    page_icon="🌱",
    layout="wide"
)

st.title("🌱 RWI MIS Reports")
st.caption("Monitoring, Evaluation and Reporting System")

# --------------------------------------------------
# GOOGLE SHEETS CONNECTION
# --------------------------------------------------

@st.cache_data(ttl=300)
def load_nf_targets():

    scope = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]

    credentials = Credentials.from_service_account_info(
        st.secrets["gcp"],
        scopes=scope
    )

    client = gspread.authorize(credentials)

    spreadsheet = client.open_by_key(
        "1LKSlMcyoiPCCD0vHc-PjvTL7IOoZaoJYsXSjRLg3o-0"
    )

    worksheet = spreadsheet.worksheet("NF-target")

    data = worksheet.get_all_records()

    df = pd.DataFrame(data)

    return df


# --------------------------------------------------
# SIDEBAR NAVIGATION
# --------------------------------------------------

st.sidebar.title("RWI MIS Reports")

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

# --------------------------------------------------
# NATURAL FARMING REPORT
# --------------------------------------------------

if report == "Natural Farming (NF)":

    st.header("Natural Farming – NF Report")

    try:

        df = load_nf_targets()

        st.success("NF target data connected successfully!")

        # Financial year selection
        year_columns = [
            "2024-25",
            "2025-26",
            "2026-27",
            "2027-28"
        ]

        selected_year = st.selectbox(
            "Select Financial Year",
            year_columns
        )

        # Filter Natural Farming activity
        nf_df = df[
            df["Activity"].astype(str).str.strip().str.lower()
            == "natural farming"
        ].copy()

        # Convert target column to numeric
        nf_df[selected_year] = pd.to_numeric(
            nf_df[selected_year],
            errors="coerce"
        ).fillna(0)

        # NGO-wise target
        target_summary = (
            nf_df.groupby("NGO", as_index=False)[selected_year]
            .sum()
        )

        target_summary = target_summary.rename(
            columns={selected_year: "Target Acres"}
        )

        st.subheader("NGO-wise NF Target")

        st.dataframe(
            target_summary,
            use_container_width=True,
            hide_index=True
        )

        total_target = target_summary["Target Acres"].sum()

        st.metric(
            "Total NF Target (Acres)",
            f"{total_target:,.2f}"
        )

        
        # Download Excel
        from io import BytesIO

        output = BytesIO()

        target_summary.to_excel(
            output,
            index=False,
            engine="openpyxl"
        )

        st.download_button(
            label="Download NF Target Excel",
            data=output.getvalue(),
            file_name=f"NF_Target_{selected_year}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    except Exception as e:
        st.error("Unable to load NF target data.")
        st.exception(e)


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
st.caption("RWI | MIS & Monitoring Reporting System")
