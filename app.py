import streamlit as st
from PIL import Image, ImageFilter
import numpy as np
import pandas as pd
from datetime import datetime

st.set_page_config(page_title="GroundEye", page_icon="🔎", layout="wide")

if "history" not in st.session_state:
    st.session_state.history = []

def inspect_image(upload):
    if upload is None:
        return "MISSING", "No image supplied"
    img = Image.open(upload).convert("L")
    w, h = img.size
    edges = img.filter(ImageFilter.FIND_EDGES)
    sharpness = float(np.asarray(edges).var())
    if min(w, h) < 500:
        return "LOW RESOLUTION", f"{w}×{h}px; try a higher-resolution image"
    if sharpness < 35:
        return "RETAKE SUGGESTED", f"{w}×{h}px; image may be blurry or low-detail"
    return "IMAGE ACCEPTABLE", f"{w}×{h}px; clarity score {sharpness:.1f}"

st.title("🔎 GroundEye")
st.caption("Ground-based visual inspection demo with an Inspection Passport")
st.warning("DEMO ONLY: This app does not certify electrical infrastructure as safe. Sensor values are simulated, and image checks assess image clarity only—not electrical faults.")

page = st.sidebar.radio("Navigate", ["Dashboard", "New Inspection", "Inspection History"])

if page == "Dashboard":
    st.header("Inspection dashboard")
    a, b, c = st.columns(3)
    a.metric("Inspections saved", len(st.session_state.history))
    b.metric("No issue in tested checks", sum(x["Status"] == "NO ISSUE IN TESTED CHECKS" for x in st.session_state.history))
    c.metric("Needs review", sum(x["Status"] != "NO ISSUE IN TESTED CHECKS" for x in st.session_state.history))
    st.info("Start a new inspection to capture three views and generate an Inspection Passport.")
    st.subheader("How the demo works")
    st.markdown("1. Enter a demo pole ID.\n2. Capture or upload front, side and back views.\n3. Review image clarity and enter simulated sensor readings.\n4. Generate a Passport showing completed and missing checks.")

elif page == "New Inspection":
    st.header("New inspection")
    pole_id = st.text_input("Demo pole ID", placeholder="e.g. DEMO-001")
    st.subheader("Capture or upload three views")
    st.caption("On a phone, open this deployed website in a browser and use the camera option if available.")
    col1, col2, col3 = st.columns(3)
    with col1:
        front = st.camera_input("Front view", key="front_cam")
        if front is None:
            front = st.file_uploader("Or upload front image", type=["jpg", "jpeg", "png"], key="front_file")
    with col2:
        side = st.camera_input("Side view", key="side_cam")
        if side is None:
            side = st.file_uploader("Or upload side image", type=["jpg", "jpeg", "png"], key="side_file")
    with col3:
        back = st.camera_input("Back view", key="back_cam")
        if back is None:
            back = st.file_uploader("Or upload back image", type=["jpg", "jpeg", "png"], key="back_file")

    st.subheader("Simulated sensor readings")
    c1, c2 = st.columns(2)
    with c1:
        tilt = st.slider("Simulated tilt (degrees)", 0, 30, 2)
    with c2:
        temperature = st.slider("Simulated temperature (°C)", 20, 60, 29)

    visual = st.selectbox("Visual observation (manual demo input)",
                          ["Not checked", "No visible issue selected", "Possible visible issue selected"])
    if st.button("Generate Inspection Passport", type="primary"):
        if not pole_id.strip():
            st.error("Please enter a demo pole ID.")
        elif not all([front, side, back]):
            st.error("Please provide all three views before generating the Passport.")
        else:
            results = {}
            for name, file in [("Front", front), ("Side", side), ("Back", back)]:
                results[name] = inspect_image(file)
            image_ok = all(v[0] == "IMAGE ACCEPTABLE" for v in results.values())
            sensor_warning = tilt > 10 or temperature > 35

            if not image_ok:
                status = "IMAGE REVIEW REQUIRED"
            elif visual == "Possible visible issue selected":
                status = "POSSIBLE ISSUE — HUMAN REVIEW"
            elif visual == "Not checked":
                status = "VISUAL CHECK INCOMPLETE"
            elif sensor_warning:
                status = "SENSOR THRESHOLD FLAG — DEMO"
            else:
                status = "NO ISSUE IN TESTED CHECKS"

            report = {
                "Time": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "Pole ID": pole_id.strip(),
                "Status": status,
                "Tilt (°)": tilt,
                "Temperature (°C)": temperature,
                "Visual observation": visual,
                "Views complete": "3/3"
            }
            st.session_state.history.append(report)

            st.divider()
            st.subheader(f"Inspection Passport — {pole_id.strip()}")
            st.write("**Overall demo status:**", status)
            for name, (label, detail) in results.items():
                st.write(f"**{name}:** {label} — {detail}")
            st.write(f"**Simulated tilt:** {tilt}°")
            st.write(f"**Simulated temperature:** {temperature}°C")
            st.write(f"**Manual observation:** {visual}")
            st.success("Passport generated for this demo session.")
            st.caption("Illustrative thresholds only. This result is not a real pole-safety assessment or certificate.")

elif page == "Inspection History":
    st.header("Inspection history")
    if not st.session_state.history:
        st.info("No inspections saved in this browser session yet.")
    else:
        df = pd.DataFrame(st.session_state.history)
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.download_button("Download inspection history (CSV)",
                           df.to_csv(index=False).encode("utf-8"),
                           file_name="groundeye_inspection_history.csv",
                           mime="text/csv")
        if st.button("Clear this session's history"):
            st.session_state.history = []
            st.rerun()
