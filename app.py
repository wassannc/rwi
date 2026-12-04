import streamlit as st
import pandas as pd
import altair as alt
import gspread
from io import BytesIO
import requests
from io import StringIO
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

@st.cache_data(ttl=300)
def load_institutions_targets():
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

    return pd.DataFrame(data)


@st.cache_data(ttl=300)
def load_institutions_progress():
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

    worksheet = spreadsheet.worksheet("Institutions-progress")
    data = worksheet.get_all_records()

    return pd.DataFrame(data)
# ==========================================
# INSTITUTIONS - LOAD GOOGLE SHEET DATA
# ==========================================

institutions_target_df = pd.DataFrame(
    spreadsheet.worksheet("NF-target").get_all_records()
)

institutions_progress_df = pd.DataFrame(
    spreadsheet.worksheet("Institutions-progress").get_all_records()
)

# --------------------------------------------------
# ODK CENTRAL - NF ENTITY DATA
# LOAD ALL ENTITY PROPERTIES
# --------------------------------------------------

@st.cache_data(ttl=300)
def load_nf_progress():

    odk_url = st.secrets["ODK_URL"].rstrip("/")
    username = st.secrets["USERNAME"]
    password = st.secrets["PASSWORD"]
    project_id = st.secrets["PROJECT_ID"]

    entity_list = "farmers-rwi"

    url = (
        f"{odk_url}/projects/{project_id}"
        f"/datasets/{entity_list}/entities.csv"
    )

    response = requests.get(
        url,
        auth=(username, password),
        timeout=120
    )

    response.raise_for_status()

    progress_df = pd.read_csv(
        StringIO(response.text),
        dtype=str
    ).fillna("")

    return progress_df


@st.cache_data(ttl=300)
def load_fallow_progress():

    odk_url = st.secrets["ODK_URL"].rstrip("/")
    username = st.secrets["USERNAME"]
    password = st.secrets["PASSWORD"]
    project_id = st.secrets["PROJECT_ID"]

    entity_list = "farmers-fallow"

    url = (
        f"{odk_url}/projects/{project_id}"
        f"/datasets/{entity_list}/entities.csv"
    )

    response = requests.get(
        url,
        auth=(username, password),
        timeout=120
    )

    response.raise_for_status()

    fallow_df = pd.read_csv(
        StringIO(response.text),
        dtype=str
    ).fillna("")

    return fallow_df
    

@st.cache_data(ttl=300)
def load_cb_progress():

    odk_url = st.secrets["ODK_URL"].rstrip("/")
    username = st.secrets["USERNAME"]
    password = st.secrets["PASSWORD"]
    project_id = st.secrets["PROJECT_ID"]

    form_id = "Capacity_building"

    url = (
        f"{odk_url}/projects/{project_id}"
        f"/forms/{form_id}.svc/Submissions"
    )

    response = requests.get(
        url,
        auth=(username, password),
        params={"$top": 10000},
        timeout=120
    )

    response.raise_for_status()

    cb_df = pd.DataFrame(response.json().get("value", []))

    if cb_df.empty:
        return cb_df

    # Extract NGO
    cb_df["ngo"] = cb_df["CB1"].apply(
        lambda x: x.get("ngo", "") if isinstance(x, dict) else ""
    )

    # Extract location
    for field in ["block", "gp", "village"]:
        cb_df[field] = cb_df["participants_location"].apply(
            lambda x: x.get(field, "") if isinstance(x, dict) else ""
        )

    # Extract participant details from the CB2 group.
    # ODK Central may return a group as a nested object, while some
    # exports expose the same field as a flattened column.
    def get_cb2_value(row, field):
        cb2_group = row.get("CB2", {})
        if isinstance(cb2_group, dict) and field in cb2_group:
            return cb2_group.get(field, "")

        # Support flattened OData/export column names as well.
        for column_name in (
            f"CB2-{field}",
            f"CB2/{field}",
            f"CB2_{field}",
        ):
            if column_name in row.index:
                return row.get(column_name, "")

        return ""

    for field in ["total_members", "male", "female", "from_date"]:
        cb_df[field] = cb_df.apply(
            lambda row: get_cb2_value(row, field), axis=1
        )

    # Convert participant counts to numbers
    for field in ["total_members", "male", "female"]:
        cb_df[field] = pd.to_numeric(
            cb_df[field], errors="coerce"
        ).fillna(0)

    return cb_df.fillna("")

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
# LOAD TARGET AND NF ENTITY DATA
# --------------------------------------------------

try:
    targets_df = load_nf_targets()

    institutions_target_df = load_institutions_targets()
    institutions_progress_df = load_institutions_progress()

    ngo_list = sorted(
        targets_df["NGO"].dropna().astype(str).str.strip().unique().tolist()
    )

except Exception as e:
    targets_df = pd.DataFrame()
    institutions_target_df = pd.DataFrame()
    institutions_progress_df = pd.DataFrame()
    ngo_list = []

    st.error("Unable to load target data.")
    st.exception(e)
  
try:
    progress_df = load_nf_progress()
    fallow_df = load_fallow_progress()
    cb_df = load_cb_progress()


except Exception as e:
    progress_df = pd.DataFrame()
    fallow_df = pd.DataFrame()
    cb_df = pd.DataFrame()

    st.error("Unable to load ODK data.")
    st.exception(e)

st.write("Institutions target rows:", len(institutions_target_df))
st.write("Institutions progress rows:", len(institutions_progress_df))

st.write("Institutions target preview:")
st.dataframe(institutions_target_df.head())

st.write("Institutions progress preview:")
st.dataframe(institutions_progress_df.head())
# --------------------------------------------------
# COMMON REPORT FILTERS
# --------------------------------------------------

st.subheader("Common Report Filters")


# Helper function to get unique values
def get_unique_values(df, column):

    if df.empty or column not in df.columns:
        return []

    return sorted(
        df[column]
        .dropna()
        .astype(str)
        .str.strip()
        .loc[lambda x: x != ""]
        .unique()
        .tolist()
    )

# Start with all NF Entity records
filter_df = progress_df.copy()
# --------------------------------------------------
# NGO FILTER
# NGO names come from Google Sheets
# --------------------------------------------------

filter1, filter2, filter3, filter4, filter5 = st.columns(5)

with filter1:

    selected_ngo = st.selectbox(
        "Select NGO",
        ["All"] + ngo_list,
        key="common_ngo"
    )


# Apply NGO filter to Entity data
if selected_ngo != "All" and not filter_df.empty:

    filter_df = filter_df[
        filter_df["ngo"]
        .astype(str)
        .str.strip()
        .str.upper()
        == selected_ngo.strip().upper()
    ]


# --------------------------------------------------
# BLOCK FILTER
# --------------------------------------------------

block_list = get_unique_values(
    filter_df,
    "block"
)

with filter2:

    selected_block = st.selectbox(
        "Select Block",
        ["All"] + block_list,
        key="common_block"
    )


if selected_block != "All" and not filter_df.empty:

    filter_df = filter_df[
        filter_df["block"]
        .astype(str)
        .str.strip()
        == selected_block
    ]


# --------------------------------------------------
# GP FILTER
# --------------------------------------------------

gp_list = get_unique_values(
    filter_df,
    "gp"
)

with filter3:

    selected_gp = st.selectbox(
        "Select GP",
        ["All"] + gp_list,
        key="common_gp"
    )
if selected_gp != "All" and not filter_df.empty:

    filter_df = filter_df[
        filter_df["gp"]
        .astype(str)
        .str.strip()
        == selected_gp
    ]


# --------------------------------------------------
# VILLAGE FILTER
# --------------------------------------------------

village_list = get_unique_values(
    filter_df,
    "village"
)

with filter4:

    selected_village = st.selectbox(
        "Select Village",
        ["All"] + village_list,
        key="common_village"
    )


if selected_village != "All" and not filter_df.empty:

    filter_df = filter_df[
        filter_df["village"]
        .astype(str)
        .str.strip()
        == selected_village
    ]

# --------------------------------------------------
# FINANCIAL YEAR FILTER
# --------------------------------------------------

year_columns = [
    "All",
    "2024-25",
    "2025-26",
    "2026-27",
    "2027-28"
]

with filter5:

    selected_year = st.selectbox(
        "Select Financial Year",
        year_columns,
        key="common_year"
    )

st.divider()
# --------------------------------------------------
# FALLOW LANDS - APPLY COMMON FILTERS
# --------------------------------------------------

fallow_filter_df = fallow_df.copy()

# NGO filter
if selected_ngo != "All":
    fallow_filter_df = fallow_filter_df[
        fallow_filter_df["ngo"]
        .astype(str).str.strip().str.upper()
        == selected_ngo.strip().upper()
    ]

# Block filter
if selected_block != "All":
    fallow_filter_df = fallow_filter_df[
        fallow_filter_df["block"].astype(str).str.strip()
        == selected_block
    ]

# GP filter
if selected_gp != "All":
    fallow_filter_df = fallow_filter_df[
        fallow_filter_df["gp"].astype(str).str.strip()
        == selected_gp
    ]

# Village filter
if selected_village != "All":
    fallow_filter_df = fallow_filter_df[
        fallow_filter_df["village"].astype(str).str.strip()
        == selected_village
    ]

# --------------------------------------------------
# NATURAL FARMING REPORT
# --------------------------------------------------

if report == "Natural Farming (NF)":

    st.header("Natural Farming – NF Report")

    # --------------------------------------------------
    # VILLAGE WISE AND GP WISE NF PROGRESS
    # --------------------------------------------------

    nf_progress_filtered = filter_df.copy()

    if nf_progress_filtered.empty:

        st.warning(
            "No NF Entity records found for the selected filters."
        )

    else:

        required_columns = [
            "village",
            "gp",
            "crop_type",
            "main_crop",
            "farmer_id",
            "plot_id",
            "area"
        ]

        missing_columns = [
            col for col in required_columns
            if col not in nf_progress_filtered.columns
        ]

        if missing_columns:

            st.error(
                f"Missing Entity columns: {missing_columns}"
            )

        else:

            # ------------------------------------------
            # CLEAN ENTITY DATA
            # ------------------------------------------

            text_columns = [
                "village",
                "gp",
                "crop_type",
                "main_crop",
                "farmer_id",
                "plot_id"
            ]

            for col in text_columns:

                nf_progress_filtered[col] = (
                    nf_progress_filtered[col]
                    .astype(str)
                    .str.strip()
                )

            nf_progress_filtered["area"] = pd.to_numeric(
                nf_progress_filtered["area"],
                errors="coerce"
            ).fillna(0)

            # Remove records without plot ID
            nf_progress_filtered = nf_progress_filtered[
                nf_progress_filtered["plot_id"].notna()
                & (nf_progress_filtered["plot_id"] != "")
                & (nf_progress_filtered["plot_id"] != "nan")
            ]

            # Valid farmer records
            valid_farmers = nf_progress_filtered[
                nf_progress_filtered["farmer_id"].notna()
                & (nf_progress_filtered["farmer_id"] != "")
                & (nf_progress_filtered["farmer_id"] != "nan")
            ]

            # ------------------------------------------
            # LEFT TABLE - VILLAGE WISE
            # ------------------------------------------

            village_col, gp_col = st.columns(2)

            with village_col:

                st.subheader(
                    "Village / Crop wise NF Extent in Ha"
                )

                # Unique plots within village and crop
                village_unique_plots = (
                    nf_progress_filtered
                    .groupby(
                        [
                            "village",
                            "crop_type",
                            "main_crop",
                            "plot_id"
                        ],
                        as_index=False
                    )
                    .agg(
                        area=("area", "max")
                    )
                )

                # Convert unique village plot areas from acres to hectares
                village_unique_plots["area_ha"] = (
                    village_unique_plots["area"] * 0.404686
                )

                # Village crop-wise extent
                village_extent = (
                    village_unique_plots
                    .groupby(
                        [
                            "village",
                            "crop_type",
                            "main_crop"
                        ],
                        as_index=False
                    )
                    .agg(
                        **{
                            "NF extent-ha": (
                                "area_ha",
                                "sum"
                            )
                        }
                    )
                )

                # Unique farmers by village and crop
                village_farmers = (
                    valid_farmers
                    .groupby(
                        [
                            "village",
                            "crop_type",
                            "main_crop"
                        ],
                        as_index=False
                    )
                    .agg(
                        **{
                            "Total farmers": (
                                "farmer_id",
                                "nunique"
                            )
                        }
                    )
                )

                village_summary = village_extent.merge(
                    village_farmers,
                    on=[
                        "village",
                        "crop_type",
                        "main_crop"
                    ],
                    how="left"
                )

                village_summary = village_summary.rename(
                    columns={
                        "village": "Village"
                    }
                )

                village_summary = village_summary[
                    [
                        "Village",
                        "crop_type",
                        "main_crop",
                        "Total farmers",
                        "NF extent-ha"
                    ]
                ]

                village_summary = village_summary.sort_values(
                    [
                        "Village",
                        "crop_type",
                        "main_crop"
                    ]
                ).reset_index(drop=True)

                # Village total row
                village_total = pd.DataFrame(
                    [
                        {
                            "Village": "Total",
                            "crop_type": "",
                            "main_crop": "",
                            "Total farmers": (
                                valid_farmers["farmer_id"].nunique()
                            ),
                            "NF extent-ha": (
                                village_unique_plots["area_ha"].sum()
                            )
                        }
                    ]
                )

                village_summary = pd.concat(
                    [
                        village_summary,
                        village_total
                    ],
                    ignore_index=True
                )

                st.dataframe(
                    village_summary,
                    use_container_width=True,
                    hide_index=True,
                    height=350
                )

            # ------------------------------------------
            # RIGHT TABLE - GP WISE
            # ------------------------------------------

            with gp_col:

                st.subheader(
                    "GP / Crop wise NF Extent in Ha"
                )

                # Unique plots within GP and crop
                gp_unique_plots = (
                    nf_progress_filtered
                    .groupby(
                        [
                            "gp",
                            "village",
                            "crop_type",
                            "main_crop",
                            "plot_id"
                        ],
                        as_index=False
                    )
                    .agg(
                        area=("area", "max")
                    )
                )
                
                # Convert unique GP plot areas from acres to hectares
                gp_unique_plots["area_ha"] = (
                    gp_unique_plots["area"] * 0.404686
                )
                # GP crop-wise extent
                gp_extent = (
                    gp_unique_plots
                    .groupby(
                        [
                            "gp",
                            "crop_type",
                            "main_crop"
                        ],
                        as_index=False
                    )
                    .agg(
                        **{
                            "NF extent-ha": (
                                "area_ha",
                                "sum"
                            )
                        }
                    )
                )

                # GP crop-wise unique farmers
                gp_farmers = (
                    valid_farmers
                    .groupby(
                        [
                            "gp",
                            "crop_type",
                            "main_crop"
                        ],
                        as_index=False
                    )
                    .agg(
                        **{
                            "Total farmers": (
                                "farmer_id",
                                "nunique"
                            ),
                            "Villages": (
                                "village",
                                "nunique"
                            )
                        }
                    )
                )

                gp_summary = gp_extent.merge(
                    gp_farmers,
                    on=[
                        "gp",
                        "crop_type",
                        "main_crop"
                    ],
                    how="left"
                )

                gp_summary = gp_summary.rename(
                    columns={
                        "gp": "GP"
                    }
                )

                gp_summary = gp_summary[
                    [
                        "GP",
                        "Villages",
                        "crop_type",
                        "main_crop",
                        "Total farmers",
                        "NF extent-ha"
                    ]
                ]

                gp_summary = gp_summary.sort_values(
                    [
                        "GP",
                        "crop_type",
                        "main_crop"
                    ]
                ).reset_index(drop=True)

                # GP total row
                gp_total = pd.DataFrame(
                    [
                        {
                            "GP": "Total",
                            "Villages": (
                                nf_progress_filtered["village"]
                                .nunique()
                            ),
                            "crop_type": "",
                            "main_crop": "",
                            "Total farmers": (
                                valid_farmers["farmer_id"].nunique()
                            ),
                            "NF extent-ha": (
                                gp_unique_plots["area_ha"].sum()
                            )
                        }
                    ]
                )

                gp_summary = pd.concat(
                    [
                        gp_summary,
                        gp_total
                    ],
                    ignore_index=True
                )

                st.dataframe(
                    gp_summary,
                    use_container_width=True,
                    hide_index=True,
                    height=350
                )
        
    # --------------------------------------------------
    # NF AWARENESS & NGO WISE NF ADOPTION
    # --------------------------------------------------
    awareness_df = filter_df.copy()

    if not awareness_df.empty:

        # Clean fields
        for col in [
            "ngo", "block", "gp", "village",
            "farmer_id", "plot_id"
        ]:
            if col in awareness_df.columns:
                awareness_df[col] = (
                    awareness_df[col]
                    .astype(str)
                    .str.strip()
                )
        # Unique valid village records
        valid_villages = awareness_df[
            awareness_df["village"].notna()
            & (awareness_df["village"] != "")
            & (awareness_df["village"].str.lower() != "nan")
        ].drop_duplicates(
            subset=["ngo", "block", "gp", "village"]
        )

        awareness_df["area"] = pd.to_numeric(
            awareness_df["area"],
            errors="coerce"
        ).fillna(0)

        # Remove blank farmer IDs
        valid_awareness_farmers = awareness_df[
            awareness_df["farmer_id"].notna()
            & (awareness_df["farmer_id"] != "")
            & (awareness_df["farmer_id"] != "nan")
        ]

        # ------------------------------------------
        # NGO-WISE PROGRESS
        # ------------------------------------------

        ngo_progress = (
            awareness_df.groupby("ngo")
            .agg(
                **{
                    "Blocks covered": ("block", "nunique"),
                    "GPs covered": ("gp", "nunique")
                }
            )
            .reset_index()
        )

        # Unique villages per NGO
        ngo_villages = (
            valid_villages.groupby("ngo")
            .size()
            .reset_index(name="Villages covered")
        )

        ngo_progress = ngo_progress.merge(
            ngo_villages,
            on="ngo",
            how="left"
        )

        ngo_farmers = (
            valid_awareness_farmers
            .groupby("ngo")["farmer_id"]
            .nunique()
            .reset_index(name="Farmers covered")
        )

        # Unique plot extent
        ngo_unique_plots = (
            awareness_df[
                awareness_df["plot_id"].notna()
                & (awareness_df["plot_id"] != "")
                & (awareness_df["plot_id"] != "nan")
            ]
            .groupby(
                ["ngo", "block", "gp", "village", "plot_id"],
                as_index=False
            )
            .agg(area=("area", "max"))
        )
        # Convert unique plot extent from acres to hectares
        ngo_unique_plots["area_ha"] = (
            ngo_unique_plots["area"] * 0.404686
        )

        ngo_extent = (
            ngo_unique_plots
            .groupby("ngo")["area_ha"]
            .sum()
            .reset_index(name="Extent covered-ha")
        )

        ngo_summary = (
            ngo_progress
            .merge(ngo_farmers, on="ngo", how="left")
            .merge(ngo_extent, on="ngo", how="left")
        )

        ngo_summary = ngo_summary.rename(
            columns={"ngo": "NGO"}
        )


        # ------------------------------------------
        # TARGET FARMERS
        # ------------------------------------------

        # Detect target farmer column if available
        possible_target_columns = [
            "Target Farmers",
            "Target farmers",
            "target_farmers",
            "Target Farmer"
        ]

        target_farmer_col = next(
            (
                col for col in possible_target_columns
                if col in targets_df.columns
            ),
            None
        )

        if target_farmer_col:

            farmer_targets = targets_df.copy()

            if "Activity" in farmer_targets.columns:
                farmer_targets = farmer_targets[
                    farmer_targets["Activity"]
                    .astype(str).str.strip().str.lower()
                    == "natural farming"
                ]

            farmer_targets[target_farmer_col] = pd.to_numeric(
                farmer_targets[target_farmer_col],
                errors="coerce"
            )

            target_summary = (
                farmer_targets
                .groupby("NGO")[target_farmer_col]
                .sum()
                .reset_index(name="Target Farmers")
            )

            ngo_summary = ngo_summary.merge(
                target_summary,
                on="NGO",
                how="left"
            )

        else:
            ngo_summary["Target Farmers"] = pd.NA

        # Percentage of farmers covered
        ngo_summary["% NF Farmers"] = (
            ngo_summary["Farmers covered"]
            / ngo_summary["Target Farmers"]
            .replace(0, pd.NA)
            * 100
        )

        # ------------------------------------------
        # DISPLAY TWO TABLES SIDE BY SIDE
        # ------------------------------------------

        awareness_col, adoption_col = st.columns(2)

        # ==========================================
        # LEFT TABLE - NF AWARENESS
        # ==========================================

        with awareness_col:

            st.subheader("NF-Awareness")

            awareness_table = ngo_summary[
                [
                    "NGO",
                    "Target Farmers",
                    "Villages covered",
                    "Farmers covered"
                ]
            ].copy()

            awareness_table = awareness_table.rename(
                columns={
                    "Villages covered": "Covered villages",
                    "Farmers covered": "Covered farmers"
                }
            )

            # Total row
            total_awareness = pd.DataFrame(
                [{
                    "NGO": "Total",
                    "Target Farmers": (
                        awareness_table["Target Farmers"].sum()
                    ),
                    "Covered villages": valid_villages.shape[0],
                    "Covered farmers": (
                        valid_awareness_farmers["farmer_id"].nunique()
                    )
                }]
            )

            awareness_table = pd.concat(
                [awareness_table, total_awareness],
                ignore_index=True
            )

            st.dataframe(
                awareness_table,
                use_container_width=True,
                hide_index=True,
                height=350
            )

        # ==========================================
        # RIGHT TABLE - NGO WISE NF ADOPTION
        # ==========================================

        with adoption_col:

            st.subheader("NGO wise NF adoption")

            adoption_table = ngo_summary[
                [
                    "NGO",
                    "Blocks covered",
                    "GPs covered",
                    "Villages covered",
                    "Farmers covered",
                    "Extent covered-ha",
                    "% NF Farmers"
                ]
            ].copy()

            # Total row
            total_target_farmers = (
                ngo_summary["Target Farmers"].sum()
            )

            total_covered_farmers = (
                ngo_summary["Farmers covered"].sum()
            )

            if pd.notna(total_target_farmers) and total_target_farmers > 0:
                total_percentage = (
                    total_covered_farmers
                    / total_target_farmers
                    * 100
                )
            else:
                total_percentage = pd.NA

            total_adoption = pd.DataFrame(
                [{
                    "NGO": "Total",
                    "Blocks covered": awareness_df["block"].nunique(),
                    "GPs covered": awareness_df["gp"].nunique(),
                    "Villages covered": valid_villages.shape[0],
                    "Farmers covered": total_covered_farmers,
                    "Extent covered-ha": ngo_unique_plots["area_ha"].sum(),
                    "% NF Farmers": total_percentage
                }]
            )

            adoption_table = pd.concat(
                [adoption_table, total_adoption],
                ignore_index=True
            )

            st.dataframe(
                adoption_table,
                use_container_width=True,
                hide_index=True,
                height=350
            )

    else:

        st.warning("No NF progress records available for the selected filters.")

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

            # Separate farmer and acreage targets
            nf_farmers_df = nf_df[
                nf_df["Unit"].astype(str).str.strip().str.lower()
                == "farmers"
            ].copy()

            nf_acres_df = nf_df[
                nf_df["Unit"].astype(str).str.strip().str.lower()
                == "hectares"
            ].copy()

            # Apply common NGO filter
            if selected_ngo != "All":

                nf_df = nf_df[
                    nf_df["NGO"].astype(str)
                    == selected_ngo
                ]

            # Select target column based on financial year
            if selected_year == "All":
                target_column = "Total Target"
            else:
                target_column = selected_year
            
            if target_column not in nf_df.columns:
            
                st.error(
                    f"Target column '{target_column}' "
                    "was not found in the NF target sheet."
                )
            
            else:
            
                # Filter farmer targets
                nf_farmers_df = nf_df[
                    nf_df["Unit"].astype(str).str.strip().str.lower()
                    == "farmers"
                ].copy()
            
                # Filter hectare targets
                nf_acres_df = nf_df[
                    nf_df["Unit"].astype(str).str.strip().str.lower()
                    == "hectares"
                ].copy()
            
                # Apply NGO filter
                if selected_ngo != "All":
            
                    nf_farmers_df = nf_farmers_df[
                        nf_farmers_df["NGO"].astype(str).str.strip()
                        == selected_ngo
                    ]
            
                    nf_acres_df = nf_acres_df[
                        nf_acres_df["NGO"].astype(str).str.strip()
                        == selected_ngo
                    ]
            
                # Convert targets to numeric
                nf_farmers_df[target_column] = pd.to_numeric(
                    nf_farmers_df[target_column],
                    errors="coerce"
                ).fillna(0)
            
                nf_acres_df[target_column] = pd.to_numeric(
                    nf_acres_df[target_column],
                    errors="coerce"
                ).fillna(0)
            
                # Total farmer target
                target_farmers = nf_farmers_df[target_column].sum()
            
                # Total hectare target
                target_hectares = nf_acres_df[target_column].sum()
            
                # --------------------------------------
                # NF TARGET VS PROGRESS COMPARISON
                # --------------------------------------

                # Target farmers from Google Sheet
                nf_farmers_df[target_column] = pd.to_numeric(
                    nf_farmers_df[target_column],
                    errors="coerce"
                ).fillna(0)
                
                farmer_target_summary = (
                    nf_farmers_df
                    .groupby("NGO", as_index=False)[target_column]
                    .sum()
                    .rename(
                        columns={
                            target_column: "Target farmers"
                        }
                    )
                )
                # Target hectares from Google Sheet
                nf_acres_df[target_column] = pd.to_numeric(
                    nf_acres_df[target_column],
                    errors="coerce"
                ).fillna(0)
                
                target_summary = (
                    nf_acres_df
                    .groupby("NGO", as_index=False)[target_column]
                    .sum()
                    .rename(
                        columns={
                            target_column: "Target hectares"
                        }
                    )
                )
                # Use all available ODK years and seasons
                progress_for_compare = filter_df.copy()

                for col in [
                    "ngo", "block", "gp", "village",
                    "farmer_id", "plot_id"
                ]:
                    progress_for_compare[col] = (
                        progress_for_compare[col]
                        .astype(str)
                        .str.strip()
                    )

                progress_for_compare["area"] = pd.to_numeric(
                    progress_for_compare["area"],
                    errors="coerce"
                ).fillna(0)

                # Unique farmers per NGO
                valid_compare_farmers = progress_for_compare[
                    (progress_for_compare["farmer_id"] != "")
                    & (progress_for_compare["farmer_id"].str.lower() != "nan")
                ]

                unique_compare_farmers = (
                    valid_compare_farmers
                    .drop_duplicates(subset=["ngo", "farmer_id"])
                    .groupby("ngo")
                    .size()
                    .reset_index(name="Total NF farmers")
                    .rename(columns={"ngo": "NGO"})
                )

                # Unique plots per NGO, across all years and seasons
                valid_compare_plots = progress_for_compare[
                    (progress_for_compare["plot_id"] != "")
                    & (progress_for_compare["plot_id"].str.lower() != "nan")
                ]

                unique_compare_plots = (
                    valid_compare_plots
                    .groupby(
                        [
                            "ngo", "block", "gp",
                            "village", "farmer_id", "plot_id"
                        ],
                        as_index=False
                    )
                    .agg(area=("area", "max"))
                )

                # Convert unique NF plot area from acres to hectares
                unique_compare_plots["area_ha"] = (
                    unique_compare_plots["area"] * 0.404686
                )
                
                area_compare_summary = (
                    unique_compare_plots
                    .groupby("ngo")["area_ha"]
                    .sum()
                    .reset_index(name="Total NF area")
                    .rename(columns={"ngo": "NGO"})
                )

                # Combine target and progress
                comparison_summary = (
                    target_summary
                    .merge(
                        farmer_target_summary,
                        on="NGO",
                        how="left"
                    )
                    .merge(
                        unique_compare_farmers,
                        on="NGO",
                        how="left"
                    )
                    .merge(
                        area_compare_summary,
                        on="NGO",
                        how="left"
                    )
                )

                comparison_summary[
                    ["Total NF farmers", "Total NF area"]
                ] = comparison_summary[
                    ["Total NF farmers", "Total NF area"]
                ].fillna(0)

                # Farmer achievement percentage
                comparison_summary["% NF farmers"] = (
                    comparison_summary["Total NF farmers"]
                    / pd.to_numeric(
                        comparison_summary["Target farmers"],
                        errors="coerce"
                    ).replace(0, pd.NA)
                    * 100
                )

                # Area achievement percentage
                comparison_summary["% NF area"] = (
                    comparison_summary["Total NF area"]
                    / comparison_summary["Target hectares"].replace(0, pd.NA)
                    * 100
                )

                # --------------------------------------
                # DISPLAY TWO TABLES SIDE BY SIDE
                # --------------------------------------

                st.subheader(
                    f"NGO-wise NF Target vs Progress – {selected_year}"
                )

                farmer_progress_col, area_progress_col = st.columns(2)

                # Farmer target vs progress
                with farmer_progress_col:

                    st.markdown("**NF Farmers – Target vs Progress**")

                    farmer_progress_table = comparison_summary[
                        [
                            "NGO",
                            "Target farmers",
                            "Total NF farmers",
                            "% NF farmers"
                        ]
                    ].copy()

                    total_target_farmers = pd.to_numeric(
                        farmer_progress_table["Target farmers"],
                        errors="coerce"
                    ).sum()

                    total_nf_farmers = (
                        valid_compare_farmers["farmer_id"].nunique()
                    )

                    total_farmer_percentage = (
                        total_nf_farmers / total_target_farmers * 100
                        if total_target_farmers > 0
                        else pd.NA
                    )

                    farmer_progress_table = pd.concat(
                        [
                            farmer_progress_table,
                            pd.DataFrame([{
                                "NGO": "Total",
                                "Target farmers": total_target_farmers,
                                "Total NF farmers": total_nf_farmers,
                                "% NF farmers": total_farmer_percentage
                            }])
                        ],
                        ignore_index=True
                    )

                    st.dataframe(
                        farmer_progress_table,
                        use_container_width=True,
                        hide_index=True
                    )

                # Area target vs progress
                with area_progress_col:

                    st.markdown("**NF Area – Target vs Progress (Hectares)**")

                    area_progress_table = comparison_summary[
                        [
                            "NGO",
                            "Target hectares",
                            "Total NF area",
                            "% NF area"
                        ]
                    ].copy()

                    total_target_area = area_progress_table[
                        "Target hectares"
                    ].sum()

                    total_nf_area = unique_compare_plots["area_ha"].sum()

                    total_area_percentage = (
                        total_nf_area / total_target_area * 100
                        if total_target_area > 0
                        else pd.NA
                    )

                    area_progress_table = pd.concat(
                        [
                            area_progress_table,
                            pd.DataFrame([{
                                "NGO": "Total",
                                "Target hectares": total_target_area,
                                "Total NF area": total_nf_area,
                                "% NF area": total_area_percentage
                            }])
                        ],
                        ignore_index=True
                    )

                    st.dataframe(
                        area_progress_table,
                        use_container_width=True,
                        hide_index=True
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
                    "Target hectares"
                ].sum()

                st.metric(
                    "Total NF Target (Hectares)",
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
            

    except Exception as e:

        st.error("Unable to process NF target data.")
        st.exception(e)


    
# ==========================================
# CAPACITY BUILDING - CB REPORT
# ==========================================

# ==========================================
# CAPACITY BUILDING - CB REPORT
# ==========================================

if report == "Capacity Building":
    st.header("Capacity Building Report")
    cb_progress = cb_df.copy()
    if cb_progress.empty:
        st.warning("No Capacity Building progress records found.")

    else:
        # Check required ODK columns
        required_columns = [
            "ngo",
            "block",
            "gp",
            "village",
            "total_members"
        ]
    
        missing_columns = [
            col for col in required_columns
            if col not in cb_progress.columns
        ]
    
        if missing_columns:
    
            st.error(f"Missing ODK columns: {missing_columns}")
    
        else:
    
            # Clean data
            for col in required_columns:
                cb_progress[col] = (
                    cb_progress[col].astype(str).str.strip()
                )
    
            cb_progress["total_members"] = pd.to_numeric(
                cb_progress["total_members"],
                errors="coerce"
            ).fillna(0)
    
            # Remove invalid village names
            cb_progress = cb_progress[
                cb_progress["village"].ne("")
                & cb_progress["village"].str.lower().ne("nan")
            ]
    
            # Unique village-wise maximum participants
            cb_unique_villages = (
                cb_progress
                .groupby(
                    [
                        "ngo",
                        "block",
                        "gp",
                        "village"
                    ],
                    as_index=False
                )
                .agg(
                    Participants=("total_members", "max")
                )
            )
    
            # NGO-wise progress
            cb_progress_summary = (
                cb_unique_villages
                .groupby("ngo", as_index=False)
                .agg(
                    **{
                        "Villages covered": (
                            "village",
                            "nunique"
                        ),
                        "Participants covered": (
                            "Participants",
                            "sum"
                        )
                    }
                )
                .rename(columns={"ngo": "NGO"})
            )
    
            # ==========================================
            # CB TARGET FROM GOOGLE SHEET
            # ==========================================
    
            cb_targets = targets_df[
                (
                    targets_df["Activity"]
                    .astype(str).str.strip().str.upper() == "CB"
                )
                &
                (
                    targets_df["Unit"]
                    .astype(str).str.strip().str.lower() == "farmers"
                )
            ].copy()
    
            # Selected financial year
            target_column = (
                "Total Target" if selected_year == "All"
                else selected_year
            )
    
            if target_column not in cb_targets.columns:
    
                st.error(f"Target column {target_column} not found.")
    
            else:
    
                cb_targets[target_column] = pd.to_numeric(
                    cb_targets[target_column],
                    errors="coerce"
                ).fillna(0)
    
                # Apply NGO filter to targets
                if selected_ngo != "All":
                    cb_targets = cb_targets[
                        cb_targets["NGO"].astype(str).str.strip().str.upper()
                        == selected_ngo.strip().upper()
                    ]
    
                cb_target_summary = (
                    cb_targets
                    .groupby("NGO", as_index=False)[target_column]
                    .sum()
                    .rename(
                        columns={target_column: "Target participants"}
                    )
                )
    
                # Combine target and progress
                cb_summary = (
                    cb_target_summary
                    .merge(
                        cb_progress_summary,
                        on="NGO",
                        how="left"
                    )
                )
    
                cb_summary[
                    ["Villages covered", "Participants covered"]
                ] = cb_summary[
                    ["Villages covered", "Participants covered"]
                ].fillna(0)
    
                # Achievement percentage
                cb_summary["Achievement %"] = (
                    cb_summary["Participants covered"]
                    / cb_summary["Target participants"].replace(0, pd.NA)
                    * 100
                )
    
                # Display report
                st.subheader("NGO-wise Capacity Building Progress")
    
                st.dataframe(
                    cb_summary,
                    use_container_width=True,
                    hide_index=True
                )


# --------------------------------------------------
# FALLOW LANDS REPORT
# --------------------------------------------------

elif report == "Fallow Lands":

    st.header("Fallow Lands Report")

    # Load Fallow Lands Entity records
    fallow_progress_filtered = fallow_filter_df.copy()
    # Apply financial year filter
    if selected_year != "All":
        fallow_progress_filtered = fallow_progress_filtered[
            fallow_progress_filtered["year"]
            .astype(str).str.strip()
            == selected_year
        ]

    if fallow_progress_filtered.empty:

        st.warning("No Fallow Lands Entity records available.")

    else:

        # ------------------------------------------
        # CLEAN ENTITY DATA
        # ------------------------------------------

        text_columns = [
            "ngo", "block", "gp", "village",
            "farmer_id", "plot_id"
        ]

        for col in text_columns:
            fallow_progress_filtered[col] = (
                fallow_progress_filtered[col]
                .astype(str)
                .str.strip()
            )

        fallow_progress_filtered["area"] = pd.to_numeric(
            fallow_progress_filtered["area"],
            errors="coerce"
        ).fillna(0)

        # Valid farmer records
        valid_fallow_farmers = fallow_progress_filtered[
            (fallow_progress_filtered["farmer_id"] != "")
            & (fallow_progress_filtered["farmer_id"].str.lower() != "nan")
        ]

        # Valid plot records
        valid_fallow_plots = fallow_progress_filtered[
            (fallow_progress_filtered["plot_id"] != "")
            & (fallow_progress_filtered["plot_id"].str.lower() != "nan")
        ]

        # ------------------------------------------
        # UNIQUE PLOT EXTENT
        # ------------------------------------------

        fallow_unique_plots = (
            valid_fallow_plots
            .groupby(
                [
                    "ngo", "block", "gp",
                    "village", "farmer_id", "plot_id"
                ],
                as_index=False
            )
            .agg(area=("area", "max"))
        )
        # Convert unique plot area from acres to hectares
        fallow_unique_plots["area_ha"] = (
            fallow_unique_plots["area"] * 0.404686
        )

        # ------------------------------------------
        # VILLAGE WISE AND GP WISE TABLES
        # ------------------------------------------

        village_col, gp_col = st.columns(2)

        with village_col:

            st.subheader("Village-wise Fallow Lands Progress")

            village_area = (
                fallow_unique_plots
                .groupby("village", as_index=False)["area_ha"]
                .sum()
                .rename(columns={"area_ha": "Area covered-ha"})
            )

            village_farmers = (
                valid_fallow_farmers
                .groupby("village")["farmer_id"]
                .nunique()
                .reset_index(name="Farmers covered")
            )

            village_summary = village_area.merge(
                village_farmers,
                on="village",
                how="left"
            ).rename(columns={"village": "Village"})

            village_total = pd.DataFrame([{
                "Village": "Total",
                "Area covered-ha": fallow_unique_plots["area_ha"].sum(),
                "Farmers covered": valid_fallow_farmers["farmer_id"].nunique()
            }])

            village_summary = pd.concat(
                [village_summary, village_total],
                ignore_index=True
            )

            st.dataframe(
                village_summary,
                use_container_width=True,
                hide_index=True,
                height=350
            )

        with gp_col:

            st.subheader("GP-wise Fallow Lands Progress")

            gp_area = (
                fallow_unique_plots
                .groupby("gp", as_index=False)["area_ha"]
                .sum()
                .rename(columns={"area_ha": "Area covered-ha"})
            )

            gp_farmers = (
                valid_fallow_farmers
                .groupby("gp")["farmer_id"]
                .nunique()
                .reset_index(name="Farmers covered")
            )

            gp_villages = (
                fallow_unique_plots
                .groupby("gp")["village"]
                .nunique()
                .reset_index(name="Villages covered")
            )

            gp_summary = (
                gp_area
                .merge(gp_farmers, on="gp", how="left")
                .merge(gp_villages, on="gp", how="left")
                .rename(columns={"gp": "GP"})
            )

            gp_total = pd.DataFrame([{
                "GP": "Total",
                "Area covered-ha": fallow_unique_plots["area_ha"].sum(),
                "Farmers covered": valid_fallow_farmers["farmer_id"].nunique(),
                "Villages covered": fallow_unique_plots["village"].nunique()
            }])

            gp_summary = pd.concat(
                [gp_summary, gp_total],
                ignore_index=True
            )

            st.dataframe(
                gp_summary,
                use_container_width=True,
                hide_index=True,
                height=350
            )
        
        # ------------------------------------------
        # NGO WISE PROJECT LEVEL SUMMARY
        # ------------------------------------------

        st.subheader("NGO wise report / Project level report")

        # NGO-wise GP and village coverage
        ngo_locations = (
            fallow_progress_filtered
            .groupby("ngo")
            .agg(
                **{
                    "GPs covered": ("gp", "nunique"),
                    "Villages covered": ("village", "nunique")
                }
            )
            .reset_index()
        )

        # NGO-wise unique farmers
        ngo_farmers = (
            valid_fallow_farmers
            .groupby("ngo")["farmer_id"]
            .nunique()
            .reset_index(name="Farmers covered")
        )

        # NGO-wise unique plot extent
        ngo_area = (
            fallow_unique_plots
            .groupby("ngo")["area_ha"]
            .sum()
            .reset_index(name="Area covered-ha")
        )
        # Merge progress
        fallow_ngo_summary = (
            ngo_locations
            .merge(ngo_farmers, on="ngo", how="left")
            .merge(ngo_area, on="ngo", how="left")
        )

        # Fallow acreage targets from Google Sheet
        fallow_target_df = targets_df[
            targets_df["Activity"]
            .astype(str).str.strip().str.lower()
            == "fallows"
        ].copy()

        fallow_target_df = fallow_target_df[
            fallow_target_df["Unit"]
            .astype(str).str.strip().str.lower()
            == "hectares"
        ].copy()

        if selected_ngo != "All":
            fallow_target_df = fallow_target_df[
                fallow_target_df["NGO"].astype(str).str.strip().str.upper()
                == selected_ngo.strip().upper()
            ]

        
        # Select target column based on financial year
        if selected_year == "All":
            target_column = "Total Target"
        else:
            target_column = selected_year

        fallow_target_df[target_column] = pd.to_numeric(
            fallow_target_df[target_column],
            errors="coerce"
        ).fillna(0)

        fallow_targets = (
            fallow_target_df
            .groupby("NGO", as_index=False)[target_column]
            .sum()
            .rename(columns={target_column: "Target area-ha"})
        )


        fallow_ngo_summary = fallow_ngo_summary.rename(
            columns={"ngo": "NGO"}
        )

        fallow_ngo_summary = fallow_ngo_summary.merge(
            fallow_targets,
            on="NGO",
            how="left"
        )

        fallow_ngo_summary["Target area-ha"] = (
            fallow_ngo_summary["Target area-ha"].fillna(0)
        )

        fallow_ngo_summary["% of area"] = (
            fallow_ngo_summary["Area covered-ha"]
            / fallow_ngo_summary["Target area-ha"].replace(0, pd.NA)
            * 100
        )

        # Total row
        fallow_total = pd.DataFrame([{
            "NGO": "Total",
            "GPs covered": fallow_progress_filtered["gp"].nunique(),
            "Villages covered": fallow_progress_filtered["village"].nunique(),
            "Farmers covered": valid_fallow_farmers["farmer_id"].nunique(),
            "Target area-ha": fallow_targets["Target area-ha"].sum(),
            "Area covered-ha": fallow_unique_plots["area_ha"].sum(),
            "% of area": (
                fallow_unique_plots["area_ha"].sum()
                / fallow_targets["Target area-ha"].sum() * 100
                if fallow_targets["Target area-ha"].sum() > 0
                else pd.NA
            )
        }])

        fallow_ngo_summary = pd.concat(
            [fallow_ngo_summary, fallow_total],
            ignore_index=True
        )

        st.dataframe(
            fallow_ngo_summary[
                [
                    "NGO",
                    "GPs covered",
                    "Villages covered",
                    "Target area-ha",
                    "Farmers covered",
                    "Area covered-ha",
                    "% of area"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )
    
        # ------------------------------------------
        # OVERALL FALLOW LANDS TARGET VS ACHIEVEMENT
        # ------------------------------------------

        st.subheader("Overall Fallow Lands – Target vs Achievement")

        import altair as alt

        chart_df = fallow_ngo_summary[
            fallow_ngo_summary["NGO"] != "Total"
        ][
            ["NGO", "Target area-ha", "Area covered-ha"]
        ].copy()

        chart_df = chart_df.melt(
            id_vars="NGO",
            value_vars=["Target area-ha", "Area covered-ha"],
            var_name="Status",
            value_name="Area (Ha)"
        )

        fallow_chart = alt.Chart(chart_df).mark_bar().encode(
            x=alt.X("Area (Ha):Q", title="Area (Ha)"),
            y=alt.Y("NGO:N", sort="-x", title="NGO"),
            color=alt.Color("Status:N", title=""),
            xOffset="Status:N",
            tooltip=["NGO", "Status", alt.Tooltip("Area (Ha):Q", format=",.2f")]
        ).properties(
            height=350
        )

        st.altair_chart(
            fallow_chart,
            use_container_width=True
        )
# ==========================================
# INSTITUTIONS - TARGET VS ACHIEVEMENT
# ==========================================

if report == "Institutions":

    st.header("Institutions - Target vs Achievement")

    # Financial year selection
    inst_years = [
        "All",
        "2024-25",
        "2025-26",
        "2026-27",
        "2027-28"
    ]

    inst_year = st.selectbox(
        "Financial Year",
        inst_years,
        key="institutions_financial_year"
    )

    # Activity names
    inst_activities = [
        "Community_Institutions",
        "CRPs_water",
        "CRPs_nf"
    ]

    inst_activity = st.selectbox(
        "Activity",
        ["All"] + inst_activities,
        key="institutions_activity"
    )

    # Work on copies
    inst_target = institutions_target_df.copy()
    inst_progress = institutions_progress_df.copy()

    # Normalize matching fields
    for df in [inst_target, inst_progress]:

        for col in ["NGO", "Activity", "Unit"]:
            df[col] = (
                df[col].astype(str).str.strip()
            )

        df["NGO_key"] = df["NGO"].str.upper()
        df["Activity_key"] = df["Activity"].str.lower()
        df["Unit_key"] = df["Unit"].str.lower()

    # Determine columns based on financial year
    if inst_year == "All":
        target_col = "Total Target"
        progress_col = "Total achieved"
    else:
        target_col = inst_year
        progress_col = inst_year

    # Validate columns
    required_target = [
        "NGO", "Activity", "Unit", target_col
    ]

    required_progress = [
        "NGO", "Activity", "Unit", progress_col
    ]

    missing_target = [
        c for c in required_target
        if c not in inst_target.columns
    ]

    missing_progress = [
        c for c in required_progress
        if c not in inst_progress.columns
    ]

    if missing_target or missing_progress:

        st.error(
            f"Missing target columns: {missing_target}"
        )

        st.error(
            f"Missing progress columns: {missing_progress}"
        )

    else:

        # Convert values to numeric
        inst_target[target_col] = pd.to_numeric(
            inst_target[target_col],
            errors="coerce"
        ).fillna(0)

        inst_progress[progress_col] = pd.to_numeric(
            inst_progress[progress_col],
            errors="coerce"
        ).fillna(0)

        # Apply activity filter
        if inst_activity != "All":

            inst_target = inst_target[
                inst_target["Activity"] == inst_activity
            ]

            inst_progress = inst_progress[
                inst_progress["Activity"] == inst_activity
            ]

        # Aggregate target
        inst_target_summary = (
            inst_target
            .groupby(
                ["NGO_key", "Activity_key", "Unit_key"],
                as_index=False
            )
            .agg(
                Target=(target_col, "sum"),
                NGO=("NGO", "first"),
                Activity=("Activity", "first")
            )
        )

        # Aggregate achievement
        inst_progress_summary = (
            inst_progress
            .groupby(
                ["NGO_key", "Activity_key", "Unit_key"],
                as_index=False
            )
            .agg(
                Covered=(progress_col, "sum")
            )
        )

        # Merge target and progress
        inst_summary = inst_target_summary.merge(
            inst_progress_summary,
            on=["NGO_key", "Activity_key", "Unit_key"],
            how="outer"
        )

        inst_summary["NGO"] = inst_summary["NGO"].fillna(
            inst_summary["NGO_key"]
        )

        inst_summary["Target"] = (
            inst_summary["Target"].fillna(0)
        )

        inst_summary["Covered"] = (
            inst_summary["Covered"].fillna(0)
        )

        # Achievement percentage
        inst_summary["Achievement %"] = (
            inst_summary["Covered"]
            .div(inst_summary["Target"].replace(0, pd.NA))
            .mul(100)
        ).fillna(0).round(1)

        # NGO filter
        inst_ngos = ["All"] + sorted(
            inst_summary["NGO"].dropna().unique().tolist()
        )

        inst_selected_ngo = st.selectbox(
            "NGO",
            inst_ngos,
            key="institutions_ngo"
        )

        if inst_selected_ngo != "All":

            inst_summary = inst_summary[
                inst_summary["NGO_key"]
                == inst_selected_ngo.upper()
            ]

        # ==========================================
        # NGO-WISE OVERALL SUMMARY
        # ==========================================

        st.subheader("NGO-wise Target vs Covered")

        ngo_summary = (
            inst_summary
            .groupby("NGO", as_index=False)
            .agg(
                **{
                    "Total Target": ("Target", "sum"),
                    "Total Covered": ("Covered", "sum")
                }
            )
        )

        ngo_summary["Achievement %"] = (
            ngo_summary["Total Covered"]
            .div(
                ngo_summary["Total Target"].replace(0, pd.NA)
            )
            .mul(100)
        ).fillna(0).round(1)

        st.dataframe(
            ngo_summary,
            use_container_width=True,
            hide_index=True
        )

        # ==========================================
        # SUMMARY METRICS
        # ==========================================

        total_target = ngo_summary["Total Target"].sum()
        total_covered = ngo_summary["Total Covered"].sum()

        overall_achievement = (
            total_covered / total_target * 100
            if total_target > 0 else 0
        )

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Target",
            f"{total_target:,.0f}"
        )

        col2.metric(
            "Total Covered",
            f"{total_covered:,.0f}"
        )

        col3.metric(
            "Achievement",
            f"{overall_achievement:.1f}%"
        )

        # ==========================================
        # NGO-WISE TARGET VS COVERED GRAPH
        # ==========================================

        st.subheader("NGO-wise Target vs Covered")

        if not ngo_summary.empty:

            chart_data = ngo_summary.melt(
                id_vars=["NGO"],
                value_vars=["Total Target", "Total Covered"],
                var_name="Category",
                value_name="Numbers"
            )

            chart = (
                alt.Chart(chart_data)
                .mark_bar()
                .encode(
                    x=alt.X(
                        "NGO:N",
                        title="NGO",
                        sort=None
                    ),
                    y=alt.Y(
                        "Numbers:Q",
                        title="Numbers"
                    ),
                    color=alt.Color(
                        "Category:N",
                        title="Category"
                    ),
                    xOffset="Category:N",
                    tooltip=[
                        "NGO",
                        "Category",
                        "Numbers"
                    ]
                )
                .properties(height=350)
            )

            st.altair_chart(
                chart,
                use_container_width=True
            )

        # ==========================================
        # ACTIVITY-WISE NGO REPORT
        # ==========================================

        st.subheader("Activity-wise Target vs Achievement")

        for activity in inst_activities:

            activity_data = inst_summary[
                inst_summary["Activity"] == activity
            ].copy()

            if not activity_data.empty:

                st.markdown(f"**{activity.replace('_', ' ')}**")

                activity_table = activity_data[
                    [
                        "NGO",
                        "Target",
                        "Covered",
                        "Achievement %"
                    ]
                ].sort_values("NGO")

                st.dataframe(
                    activity_table,
                    use_container_width=True,
                    hide_index=True
                )

        # ==========================================
        # ACTIVITY-WISE COMPARISON GRAPH
        # ==========================================

        st.subheader("Activity-wise Achievement")

        activity_summary = (
            inst_summary
            .groupby("Activity", as_index=False)
            .agg(
                Target=("Target", "sum"),
                Covered=("Covered", "sum")
            )
        )

        if not activity_summary.empty:

            activity_chart_data = activity_summary.melt(
                id_vars=["Activity"],
                value_vars=["Target", "Covered"],
                var_name="Category",
                value_name="Numbers"
            )

            activity_chart = (
                alt.Chart(activity_chart_data)
                .mark_bar()
                .encode(
                    x=alt.X(
                        "Activity:N",
                        title="Activity",
                        axis=alt.Axis(labelAngle=-20)
                    ),
                    y=alt.Y(
                        "Numbers:Q",
                        title="Numbers"
                    ),
                    color=alt.Color(
                        "Category:N",
                        title="Category"
                    ),
                    xOffset="Category:N",
                    tooltip=[
                        "Activity",
                        "Category",
                        "Numbers"
                    ]
                )
                .properties(height=350)
            )

            st.altair_chart(
                activity_chart,
                use_container_width=True
            )
# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "RWI | MIS & Monitoring Reporting System"
)
