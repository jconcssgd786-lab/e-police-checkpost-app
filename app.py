from datetime import datetime
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="E-Police Check Post Command",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Tactical Dark Mode Styling
st.markdown(
    """
    <style>
        .stApp {
            background-color: #0A192F;
            color: #F8FAFC;
        }
        [data-testid="stSidebar"] {
            background-color: #1E293B;
            border-right: 1px solid #334155;
        }
        .ticker-box {
            background-color: #1E293B;
            border-left: 5px solid #DC2626;
            padding: 12px 16px;
            border-radius: 6px;
            margin-bottom: 16px;
            font-weight: 600;
        }
        .status-green {
            background-color: rgba(22, 163, 74, 0.18);
            border: 2px solid #16A34A;
            color: #86EFAC;
            padding: 16px;
            border-radius: 8px;
        }
        .status-yellow {
            background-color: rgba(234, 179, 8, 0.18);
            border: 2px solid #EAB308;
            color: #FDE047;
            padding: 16px;
            border-radius: 8px;
        }
        .status-red {
            background-color: rgba(220, 38, 38, 0.22);
            border: 2px solid #DC2626;
            color: #FCA5A5;
            padding: 16px;
            border-radius: 8px;
        }
        div.stButton > button {
            min-height: 48px;
            font-weight: 700;
            border-radius: 6px;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# Seed Hotlist & Demo Records
HOTLIST_PLATES = {
    "LES-24-8891": {
        "status": "RED",
        "reason": "Stolen Vehicle Alert (FIR #412/2026) — Silver Corolla Altis",
        "authority": "District Control Room",
    },
    "SGD-19-4021": {
        "status": "YELLOW",
        "reason": "2 Unpaid E-Challans & Token Tax Overdue",
        "authority": "Traffic & Excise Registry",
    },
}

HOTLIST_CNICS = {
    "38403-1122334-5": {
        "status": "RED",
        "reason": "Active Warrant / Criminal Record Match (CRO Ref #884)",
        "authority": "CRO Sargodha",
    },
    "38403-9988776-1": {
        "status": "YELLOW",
        "reason": "Expired Driving License / Pending Verification",
        "authority": "Licensing Authority",
    },
}

if "logs" not in st.session_state:
    st.session_state.logs = [
        {
            "Time": "2026-12-10 20:45:10",
            "Post": "SGD-CP-04 (Lahore Road)",
            "Type": "ANPR",
            "Identifier": "ABC-21-109",
            "Status": "GREEN",
            "Notes": "Clear — No active alerts",
            "Synced": True,
        },
        {
            "Time": "2026-12-10 20:52:34",
            "Post": "SGD-CP-04 (Lahore Road)",
            "Type": "ANPR",
            "Identifier": "SGD-19-4021",
            "Status": "YELLOW",
            "Notes": "2 Unpaid E-Challans & Token Tax Overdue",
            "Synced": True,
        },
    ]

if "entry_exit_register" not in st.session_state:
    st.session_state.entry_exit_register = []

if "backup_active" not in st.session_state:
    st.session_state.backup_active = False


def evaluate_verification(scan_type: str, raw_value: str) -> tuple[str, str, str]:
    cleaned = raw_value.strip().upper()
    if not cleaned:
        return "YELLOW", "Empty input — manual entry required", "Local Rule"
    if scan_type == "CNIC" and cleaned in HOTLIST_CNICS:
        item = HOTLIST_CNICS[cleaned]
        return item["status"], item["reason"], item["authority"]
    if scan_type == "ANPR" and cleaned in HOTLIST_PLATES:
        item = HOTLIST_PLATES[cleaned]
        return item["status"], item["reason"], item["authority"]
    return "GREEN", "Clear — No hotlist match or pending flags found", "Central Verification Node"


def render_status_banner(status: str, identifier: str, reason: str, authority: str) -> None:
    css_class = {
        "GREEN": "status-green",
        "YELLOW": "status-yellow",
        "RED": "status-red",
    }[status]
    badge = {
        "GREEN": "🟢 CLEAR — VERIFIED",
        "YELLOW": "🟡 WARNING — ACTION / CHECK REQUIRED",
        "RED": "🔴 HIGH ALERT — INTERCEPT & ESCALATE",
    }[status]
    st.markdown(
        f"""
        <div class="{css_class}">
            <div style="font-size: 1.15rem; font-weight: 800;">{badge}</div>
            <div style="margin-top: 6px;"><strong>Target:</strong> {identifier}</div>
            <div><strong>Details:</strong> {reason}</div>
            <div style="font-size: 0.85rem; opacity: 0.9; margin-top: 4px;">Source: {authority}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# Sidebar: Officer, Role, Check Post & Offline Sync Controls
with st.sidebar:
    st.title("🛡️ Check Post Control")
    officer_name = st.text_input("Officer Name & Badge", value="SI Tariq Mahmood (#4412)")
    role = st.selectbox("RBAC Role", ["FIELD_OFFICER", "POST_IN_CHARGE", "CENTRAL_ADMIN"])
    check_post = st.selectbox(
        "Active Check Post",
        [
            "SGD-CP-04 (Lahore Road)",
            "SGD-CP-01 (Sargodha Bypass)",
            "SGD-CP-07 (M-2 Motorway Link)",
        ],
    )
    gps_coords = st.text_input("GPS Coordinates", value="32.0836° N, 72.6711° E")
    offline_mode = st.toggle("Simulate Offline Mode (Queue Sync)", value=False)

    st.divider()
    if st.button("🚨 REQUEST BACKUP / ALERT NEARBY POSTS", type="primary", use_container_width=True):
        st.session_state.backup_active = True

    if st.session_state.backup_active:
        st.error("ACTIVE BACKUP DISPATCH SENT TO NEARBY CHECK POSTS")
        if st.button("Mark Backup Resolved", use_container_width=True):
            st.session_state.backup_active = False
            st.rerun()

# Header & Live BOLO Ticker
st.markdown("# E-Police Check Post Verification & Dispatch")
st.caption(f"Role: **{role}** | Active Post: **{check_post}** | GPS: **{gps_coords}**")

st.markdown(
    """
    <div class="ticker-box">
        🚨 LIVE BOLO FEED: Stolen Silver Corolla Altis (Plate: <code>LES-24-8891</code>) | Wanted Subject CNIC: <code>38403-1122334-5</code>
    </div>
    """,
    unsafe_allow_html=True,
)

# Top Metrics
df_logs = pd.DataFrame(st.session_state.logs)
total_scans = len(df_logs)
red_count = int((df_logs["Status"] == "RED").sum()) if total_scans else 0
yellow_count = int((df_logs["Status"] == "YELLOW").sum()) if total_scans else 0
pending_sync = int((~df_logs["Synced"]).sum()) if total_scans else 0

m1, m2, m3, m4 = st.columns(4)
m1.metric("Total Verifications", total_scans)
m2.metric("RED Alerts", red_count)
m3.metric("YELLOW Flags", yellow_count)
m4.metric("Pending Offline Sync", pending_sync)

st.divider()

# Main Tabs
tab_verify, tab_register, tab_history = st.tabs(
    ["🔍 Instant CNIC / ANPR Scanner", "🚧 Entry & Exit Log", "📋 Verification History & Sync"]
)

with tab_verify:
    col_left, col_right = st.columns([1.1, 1])

    with col_left:
        st.subheader("Scan / Query Subject")
        scan_mode = st.radio(
            "Verification Channel",
            ["ANPR (License Plate)", "CNIC / National ID"],
            horizontal=True,
        )
        uploaded_img = st.file_uploader(
            "Capture or Upload Plate / ID Photo (Optional OCR Preview)",
            type=["png", "jpg", "jpeg"],
        )
        if uploaded_img is not None:
            st.image(uploaded_img, caption="Uploaded Field Capture", use_container_width=True)

        if scan_mode.startswith("ANPR"):
            query_val = st.text_input(
                "Vehicle Plate Number",
                placeholder="e.g. LES-24-8891 or SGD-19-4021",
            )
            scan_code = "ANPR"
        else:
            query_val = st.text_input(
                "CNIC / National ID Number",
                placeholder="e.g. 38403-1122334-5",
            )
            scan_code = "CNIC"

        if st.button("RUN INSTANT VERIFICATION", type="primary", use_container_width=True):
            status, reason, authority = evaluate_verification(scan_code, query_val)
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            st.session_state.logs.insert(
                0,
                {
                    "Time": now_str,
                    "Post": check_post,
                    "Type": scan_code,
                    "Identifier": query_val.strip().upper() or "UNSPECIFIED",
                    "Status": status,
                    "Notes": reason,
                    "Synced": not offline_mode,
                },
            )
            st.session_state.last_result = (
                status,
                query_val.strip().upper() or "UNSPECIFIED",
                reason,
                authority,
            )

    with col_right:
        st.subheader("Verification Result")
        if "last_result" in st.session_state:
            r_status, r_id, r_reason, r_auth = st.session_state.last_result
            render_status_banner(r_status, r_id, r_reason, r_auth)
            if r_status == "RED":
                st.warning("Protocol: Hold vehicle/subject safely, notify Post In-Charge, and log entry.")
        else:
            st.info("Submit a vehicle plate or CNIC on the left to view live status.")

        st.markdown("**Quick Demo Test Values:**")
        st.code("RED Plate: LES-24-8891\nYELLOW Plate: SGD-19-4021\nRED CNIC: 38403-1122334-5\nCLEAR Plate: ABC-21-109", language="text")

with tab_register:
    st.subheader("Check Post Entry / Exit Register")
    with st.form("entry_exit_form", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        direction = c1.selectbox("Direction", ["INBOUND", "OUTBOUND"])
        driver_name = c2.text_input("Driver / Passenger Name")
        driver_id = c3.text_input("Driver CNIC / ID")

        c4, c5, c6 = st.columns(3)
        vehicle_plate = c4.text_input("Vehicle Registration No.")
        passenger_count = c5.number_input("Passenger Count", min_value=1, max_value=80, value=2)
        route_info = c6.text_input("Origin → Destination")

        remarks = st.text_input("Inspection Notes / Cargo Details")
        submitted = st.form_submit_button("Save Checkpoint Log", use_container_width=True)

        if submitted:
            st.session_state.entry_exit_register.insert(
                0,
                {
                    "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "Post": check_post,
                    "Officer": officer_name,
                    "Direction": direction,
                    "Driver": driver_name or "N/A",
                    "CNIC": driver_id or "N/A",
                    "Vehicle": vehicle_plate.upper() or "N/A",
                    "Passengers": passenger_count,
                    "Route": route_info or "N/A",
                    "Remarks": remarks or "-",
                    "Synced": not offline_mode,
                },
            )
            st.success("Checkpoint entry recorded.")

    if st.session_state.entry_exit_register:
        st.dataframe(pd.DataFrame(st.session_state.entry_exit_register), use_container_width=True)
    else:
        st.caption("No entry/exit records logged yet in this session.")

with tab_history:
    st.subheader("Audit & Verification Log")
    if not offline_mode and any(not row["Synced"] for row in st.session_state.logs):
        if st.button("Sync Queued Offline Records Now", type="primary"):
            for row in st.session_state.logs:
                row["Synced"] = True
            for row in st.session_state.entry_exit_register:
                row["Synced"] = True
            st.success("All queued offline records synced.")
            st.rerun()

    st.dataframe(pd.DataFrame(st.session_state.logs), use_container_width=True)
