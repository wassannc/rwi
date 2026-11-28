import streamlit as st
import pandas as pd
import gspread
from io import BytesIO
import requests
from google.oauth2.service_account import Credentials
# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="RWI Reports",
    layout="wide"
)

st.title("RWI Reports")


# --------------------------------------------------
# GOOGLE SHEETS CONNECTION
# --------------------------------------------------

@st.cache_data(ttl=300)
def load_nf_targets():

    scope = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]

    creds = Credentials.from_service_account_info(
        st.secrets["gcp_service_account"],
        scopes=scope
    )

    client = gspread.authorize(creds)

    spreadsheet = client.open_by_key(
        "1LKSlMcyoiPCCD0vHc-PjvTL7IOoZaoJYsXSjRLg3o-0"
    )

    worksheet = spreadsheet.worksheet("NF-target")

    data = worksheet.get_all_records()

    df = pd.DataFrame(data)

    return df
# --------------------------------------------------
# ODK CENTRAL - NF ENTITY DATA
# LOAD ALL ENTITY RECORDS USING PAGINATION
# --------------------------------------------------

@st.cache_data(ttl=300)
def load_nf_progress():

    odk_url = st.secrets["ODK_URL"].rstrip("/")
    username = st.secrets["USERNAME"]
    password = st.secrets["PASSWORD"]
    project_id = st.secrets["PROJECT_ID"]

    entity_list = "farmers-rwi"

    url = (
        f"{odk_url}/v1/projects/{project_id}"
        f"/datasets/{entity_list}.svc/Entities"
    )

    all_records = []

    params = {
        "$top": 5000
    }

    while url:

        response = requests.get(
            url,
            auth=(username, password),
            params=params,
            timeout=60
        )

        response.raise_for_status()

        data = response.json()

        # Add current page records
        records = data.get("value", [])

        all_records.extend(records)

        # Get next page URL
        url = data.get("@odata.nextLink")

        # nextLink already contains its query parameters
        params = None

    progress_df = pd.DataFrame(all_records)

    return progress_df
# --------------------------------------------------
# SIDEBAR REPORT NAVIGATION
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
# LOAD TARGET DATA
# --------------------------------------------------

try:

    targets_df = load_nf_targets()

    if targets_df.empty:
        st.warning("The NF target worksheet is empty.")

    ngo_list = sorted(
        targets_df["NGO"]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )

except Exception as e:

    targets_df = pd.DataFrame()
    ngo_list = []

    st.error("Unable to load target data.")
    st.exception(e)


# --------------------------------------------------
# COMMON REPORT FILTERS
# These filters are displayed for all 5 reports
# --------------------------------------------------

st.subheader("Common Report Filters")

filter1, filter2, filter3, filter4 = st.columns(4)

with filter1:

    selected_ngo = st.selectbox(
        "Select NGO",
        ["All"] + ngo_list,
        key="common_ngo"
    )

with filter2:

    selected_block = st.selectbox(
        "Select Block",
        ["All"],
        key="common_block"
    )

with filter3:

    selected_gp = st.selectbox(
        "Select GP",
        ["All"],
        key="common_gp"
    )

with filter4:

    selected_village = st.selectbox(
        "Select Village",
        ["All"],
        key="common_village"
    )


year_columns = [
    "2024-25",
    "2025-26",
    "2026-27",
    "2027-28"
]

selected_year = st.selectbox(
    "Select Financial Year",
    year_columns,
    key="common_year"
)

st.divider()


# --------------------------------------------------
# NATURAL FARMING REPORT
# --------------------------------------------------

if report == "Natural Farming (NF)":

    st.header("Natural Farming – NF Report")

    try:

        if targets_df.empty:
            st.warning("No target data available.")

        else:

            df = targets_df.copy()

            # Filter Natural Farming activity
            nf_df = df[
                df["Activity"]
                .astype(str)
                .str.strip()
                .str.lower()
                == "natural farming"
            ].copy()

            # Apply common NGO filter
            if selected_ngo != "All":

                nf_df = nf_df[
                    nf_df["NGO"].astype(str)
                    == selected_ngo
                ]

            # Check selected financial year
            if selected_year not in nf_df.columns:

                st.error(
                    f"Financial year column '{selected_year}' "
                    "was not found in the NF target sheet."
                )

            else:

                # Convert target to numeric
                nf_df[selected_year] = pd.to_numeric(
                    nf_df[selected_year],
                    errors="coerce"
                ).fillna(0)

                # NGO-wise target summary
                target_summary = (
                    nf_df.groupby("NGO", as_index=False)[selected_year]
                    .sum()
                )

                target_summary = target_summary.rename(
                    columns={
                        selected_year: "Target Acres"
                    }
                )

                st.subheader(
                    f"NGO-wise NF Target – {selected_year}"
                )

                st.dataframe(
                    target_summary,
                    use_container_width=True,
                    hide_index=True
                )

                # Total target
                total_target = target_summary[
                    "Target Acres"
                ].sum()

                st.metric(
                    "Total NF Target (Acres)",
                    f"{total_target:,.2f}"
                )

                # --------------------------------------
                # EXCEL DOWNLOAD
                # --------------------------------------

                output = BytesIO()

                with pd.ExcelWriter(
                    output,
                    engine="openpyxl"
                ) as writer:

                    target_summary.to_excel(
                        writer,
                        index=False,
                        sheet_name="NF Target"
                    )

                st.download_button(
                    label="Download NF Target Excel",
                    data=output.getvalue(),
                    file_name=f"NF_Target_{selected_year}.xlsx",
                    mime=(
                        "application/vnd.openxmlformats-officedocument."
                        "spreadsheetml.sheet"
                    )
                )

                # Full target data
                st.subheader("Full NF Target Data")

                st.dataframe(
                    nf_df,
                    use_container_width=True,
                    hide_index=True
                )
            
        st.subheader("NF Progress from ODK Central")

        progress_df = load_nf_progress()

        st.success(
            f"Connected to farmers-rwi: "
            f"{len(progress_df)} Entity records"
        )

        st.dataframe(
            progress_df,
            use_container_width=True,
            hide_index=True
        )

    except Exception as e:

        st.error("Unable to process NF target data.")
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

st.caption(
    "RWI | MIS & Monitoring Reporting System"
)
