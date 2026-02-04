import streamlit as st
import os
import json
import pandas as pd
from datetime import datetime
from modules import auth, database, scribe, pdf_gen, utils, email_client

# 1. PAGE CONFIG
st.set_page_config(layout="wide", page_title="Asclepius.AI", initial_sidebar_state="expanded")

# 2. GLOBAL SETTINGS & PERSISTENCE
SETTINGS_FILE = "clinic_settings.json"

# Load settings into session state immediately
if "settings_loaded" not in st.session_state:
    if os.path.exists(SETTINGS_FILE):
        with open(SETTINGS_FILE, "r") as f:
            try:
                saved_data = json.load(f)
                st.session_state.email_user = saved_data.get("email_user", "")
                st.session_state.email_pass = saved_data.get("email_pass", "")
                st.session_state.text_y_offset = saved_data.get("text_y_offset", 200)
                # If doctor name was saved, auto-authenticate
                if saved_data.get("saved_doctor_name"):
                    st.session_state.doctor_name = saved_data["saved_doctor_name"]
                    st.session_state.authenticated = True
            except:
                pass
    st.session_state.settings_loaded = True

# Ensure default states exist
for key in ["email_user", "email_pass", "text_y_offset"]:
    if key not in st.session_state: st.session_state[key] = ""
if "text_y_offset" not in st.session_state or st.session_state.text_y_offset == "":
    st.session_state.text_y_offset = 200

# 3. CSS STYLING (Aurora Gradients + Polished Sidebar)
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono&display=swap');

    .stApp {
        background-color: #0E1117;
        background-image: 
            radial-gradient(circle at 10% 20%, rgba(0, 209, 255, 0.08) 0%, transparent 40%), 
            radial-gradient(circle at 90% 80%, rgba(0, 255, 133, 0.05) 0%, transparent 40%);
        background-attachment: fixed;
        font-family: 'Inter', sans-serif;
        color: #FFFFFF;
    }

    /* SIDEBAR */
    section[data-testid="stSidebar"] {
        background-color: #0B0D11 !important;
        border-right: 1px solid #1E2329;
        width: 300px !important;
    }

    /* NAVIGATION ALIGNMENT FIX */
    div[role="radiogroup"] { 
        gap: 12px !important; 
        padding-top: 20px;
        display: flex;
        flex-direction: column;
        padding-left: 10px; /* Aligns buttons nicely */
    }
    
    div[role="radiogroup"] label {
        display: flex !important;
        align-items: center !important;
    }

    div[role="radiogroup"] label p {
        font-family: 'Inter', sans-serif;
        font-size: 13px;
        font-weight: 600;
        color: #6E7681;
        text-transform: uppercase;
        letter-spacing: 1px;
        margin-left: 10px !important; /* Spacing between circle and text */
        padding-top: 3px;
    }
    div[role="radiogroup"] label[data-checked="true"] p {
        color: #00D1FF; /* Cyan Highlight */
    }
    /* Radio Circles */
    div[role="radiogroup"] label > div:first-child {
        border: 2px solid #30363D !important;
        background: transparent !important;
    }
    div[role="radiogroup"] label[data-checked="true"] > div:first-child {
        border-color: #00D1FF !important;
        background: #00D1FF !important;
        box-shadow: 0 0 10px rgba(0, 209, 255, 0.4);
    }

    /* INPUT FIELDS */
    div[data-testid="stTextInput"] input, div[data-testid="stTextArea"] textarea, div[data-testid="stNumberInput"] input {
        background-color: #161B22 !important;
        color: white !important;
        border: 1px solid #30363D !important;
        border-radius: 6px;
    }
    
    /* BUTTONS (NO ICONS, TEXT ONLY) */
    div[data-testid="stButton"] button {
        background-color: transparent !important;
        color: #00D1FF !important;
        border: 1px solid #00D1FF !important;
        border-radius: 6px;
        text-transform: uppercase;
        font-weight: 600;
        letter-spacing: 1px;
        font-size: 12px;
    }
    div[data-testid="stButton"] button:hover {
        background-color: rgba(0, 209, 255, 0.1) !important;
    }
    
    /* PRIMARY (DELETE/CLEAR) BUTTON */
    div[data-testid="stButton"] button[kind="primary"] {
        color: #FF4B4B !important;
        border-color: #FF4B4B !important;
    }
    div[data-testid="stButton"] button[kind="primary"]:hover {
        background-color: rgba(255, 75, 75, 0.1) !important;
    }

    /* HIDE STREAMLIT UI */
    header {visibility: hidden;}
    footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

# 4. INIT AUTH & SESSION
auth.init_session()

# Initialize Medical Session State
if "draft_rx" not in st.session_state: st.session_state.draft_rx = ""
if "draft_notes" not in st.session_state: st.session_state.draft_notes = ""
for key in ["v_name", "v_age", "v_bp", "v_pulse", "v_weight", "v_temp", "v_gender"]:
    if key not in st.session_state: st.session_state[key] = ""
# Default gender
if st.session_state.v_gender == "": st.session_state.v_gender = "Male"

# =========================================================
#                       APP LOGIC
# =========================================================

if auth.check_login():
    
    # --- SIDEBAR ---
    with st.sidebar:
        st.markdown("<br>", unsafe_allow_html=True)
        # LOGO
        st.markdown("""
            <div style="text-align: center; margin-bottom: 30px;">
                <div style="
                    display: inline-flex; justify-content: center; align-items: center;
                    width: 45px; height: 45px; 
                    border: 2px solid #00FF85; border-radius: 50%; 
                    margin-bottom: 15px; box-shadow: 0 0 15px rgba(0,255,133,0.2);
                ">
                    <span style="color: #00FF85; font-size: 20px;">⚕</span>
                </div>
                <div style="font-weight: 800; font-size: 14px; letter-spacing: 2px; color: white;">ASCLEPIUS.AI</div>
            </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""<div style="color: #484F58; font-size: 10px; font-weight: 700; letter-spacing: 1px; margin-bottom: 10px; margin-left: 5px;">NAVIGATION</div>""", unsafe_allow_html=True)
        
        menu = st.radio("NAV", ["CONSULTATION CHAMBER", "ARCHIVES & RECORDS", "ANALYTICS DASHBOARD", "SETTINGS"], label_visibility="collapsed")
        
        st.markdown("<br>" * 10, unsafe_allow_html=True)
        if st.button("LOGOUT", key="logout_btn"):
            auth.logout()

    # --- MAIN CONTENT ---
    
    # HEADER
    st.markdown(f"""
        <div style="display: flex; align-items: center; margin-bottom: 40px;">
            <div style="width: 6px; height: 6px; background-color: #00FF85; border-radius: 50%; margin-right: 12px; box-shadow: 0 0 8px #00FF85;"></div>
            <div style="font-family: 'JetBrains Mono', monospace; font-size: 11px; color: #6E7681; letter-spacing: 2px; font-weight: 600;">
                ACTIVE SESSION: <span style="color: #FFFFFF;">{st.session_state.doctor_name.upper()}</span>
            </div>
        </div>
    """, unsafe_allow_html=True)

    # 1. VIEW: CONSULTATION
    if menu == "CONSULTATION CHAMBER":
        c1, c2 = st.columns([1, 1.5], gap="large")
        
        with c1:
            st.markdown("<div style='color: #00D1FF; font-size: 11px; font-weight: 700; letter-spacing: 1px; margin-bottom: 10px;'>AUDIO FEED</div>", unsafe_allow_html=True)
            audio = st.audio_input("Record Session", label_visibility="collapsed")
            if audio:
                if st.button("PROCESS RECORDING", use_container_width=True):
                    with st.spinner("ANALYZING..."):
                        raw_text = scribe.transcribe_and_extract(audio)
                        # Basic parsing
                        lines = raw_text.split('\n')
                        rx_lines = []
                        for line in lines:
                            line = line.strip()
                            if line.startswith("Name:"): st.session_state.v_name = line.replace("Name:", "").strip()
                            elif line.startswith("Age:"): st.session_state.v_age = line.replace("Age:", "").strip()
                            elif line.startswith("BP:"): st.session_state.v_bp = line.replace("BP:", "").strip()
                            elif line.startswith("Pulse:"): st.session_state.v_pulse = line.replace("Pulse:", "").strip()
                            elif line.startswith("Weight:"): st.session_state.v_weight = line.replace("Weight:", "").strip()
                            elif line.startswith("Temp:"): st.session_state.v_temp = line.replace("Temp:", "").strip()
                            elif line.startswith("Notes:"): st.session_state.draft_notes = line.replace("Notes:", "").strip()
                            else: rx_lines.append(line)
                        st.session_state.draft_rx = "\n".join(rx_lines).strip()
                        st.rerun()

            st.markdown("<br><div style='color: #00D1FF; font-size: 11px; font-weight: 700; letter-spacing: 1px; margin-bottom: 10px;'>VITALS</div>", unsafe_allow_html=True)
            vc1, vc2 = st.columns(2)
            st.session_state.v_bp = vc1.text_input("BP (mmHg)", st.session_state.v_bp)
            st.session_state.v_pulse = vc2.text_input("PULSE (bpm)", st.session_state.v_pulse)
            st.session_state.v_weight = vc1.text_input("WEIGHT (kg)", st.session_state.v_weight)
            st.session_state.v_temp = vc2.text_input("TEMP (F)", st.session_state.v_temp)

        with c2:
            st.markdown("<div style='color: #00D1FF; font-size: 11px; font-weight: 700; letter-spacing: 1px; margin-bottom: 10px;'>PATIENT IDENTITY</div>", unsafe_allow_html=True)
            # FEATURE: Added Gender Dropdown (rc3)
            rc1, rc2, rc3 = st.columns([3, 1, 1.5])
            st.session_state.v_name = rc1.text_input("FULL NAME", st.session_state.v_name)
            st.session_state.v_age = rc2.text_input("AGE", st.session_state.v_age)
            st.session_state.v_gender = rc3.selectbox("GENDER", ["Male", "Female", "Other"], index=0 if st.session_state.v_gender=="Male" else 1)
            
            st.markdown("<br><div style='color: #00D1FF; font-size: 11px; font-weight: 700; letter-spacing: 1px; margin-bottom: 10px;'>CLINICAL ASSESSMENT</div>", unsafe_allow_html=True)
            body = st.text_area("PRESCRIPTION / DIAGNOSIS", st.session_state.draft_rx, height=250)
            notes = st.text_area("PRIVATE CLINICAL NOTES", st.session_state.draft_notes, height=100)
            st.markdown("<br>", unsafe_allow_html=True)
            
            # FEATURE: Clear Button & Logic
            b1, b2 = st.columns([3, 1])
            with b1:
                if st.button("FINALIZE & DOWNLOAD RECORD", use_container_width=True):
                    vitals = {"BP": st.session_state.v_bp, "Pulse": st.session_state.v_pulse, "Weight": st.session_state.v_weight, "Temp": st.session_state.v_temp}
                    # Combine Age + Gender for PDF
                    age_str = f"{st.session_state.v_age} | {st.session_state.v_gender}"
                    pdf_data = pdf_gen.create_pdf(st.session_state.doctor_name, st.session_state.v_name, age_str, body, notes, vitals)
                    database.save_data(st.session_state.doctor_name, st.session_state.v_name, st.session_state.v_age, "See Rx", body, notes, st.session_state.v_bp, st.session_state.v_pulse, st.session_state.v_weight, st.session_state.v_temp)
                    st.download_button("DOWNLOAD PDF", pdf_data, file_name=f"{st.session_state.v_name}.pdf", mime="application/pdf", use_container_width=True)
                    st.success("RECORD SECURED.")
            with b2:
                if st.button("CLEAR", type="primary", use_container_width=True):
                    for k in ["v_name", "v_age", "v_bp", "v_pulse", "v_weight", "v_temp", "draft_rx", "draft_notes"]:
                        st.session_state[k] = ""
                    st.rerun()

    # 2. VIEW: ARCHIVES
    elif menu == "ARCHIVES & RECORDS":
        st.markdown("<h3 style='font-family: Inter; font-weight: 600;'>PATIENT ARCHIVES</h3>", unsafe_allow_html=True)
        df = database.load_data()
        
        if not df.empty:
            for index, row in df.iterrows():
                with st.expander(f"{row['Date']}  |  {row['Patient Name']}"):
                    # PDF Generation for this record
                    vitals_recovered = {"BP": row.get('BP', '--'), "Pulse": row.get('Pulse', '--'), "Weight": row.get('Weight', '--'), "Temp": row.get('Temp', '--')}
                    pdf_data = pdf_gen.create_pdf(row['Doctor'], row['Patient Name'], row['Age'], row['Full_Prescription'], row['Doctors_Notes'], vitals_recovered)
                    
                    st.write(f"**DIAGNOSIS:** {row['Diagnosis']}")
                    st.write(f"**RX:** {row['Full_Prescription']}")
                    st.markdown("<div style='height: 20px'></div>", unsafe_allow_html=True)

                    # CONTROL GRID (Download | WhatsApp | Gmail | Delete)
                    c_dl, c_wa, c_mail, c_del = st.columns([1.5, 1.5, 2, 1.5])

                    # FIX: Unique Keys Added to avoid StreamlitDuplicateElementId
                    with c_dl:
                        st.download_button(
                            "DOWNLOAD PDF", 
                            pdf_data, 
                            file_name=f"{row['Patient Name']}.pdf", 
                            mime="application/pdf", 
                            use_container_width=True,
                            key=f"dl_{index}" 
                        )

                    with c_wa:
                        msg = f"Hello {row['Patient Name']}, here is your digital prescription."
                        whatsapp_url = f"https://wa.me/?text={utils.url_encode(msg)}"
                        st.link_button("WHATSAPP SHARE", whatsapp_url, use_container_width=True)

                    with c_mail:
                        # GMAIL INTEGRATION
                        with st.popover("GMAIL SHARE", use_container_width=True):
                            recipient = st.text_input("Patient Email", placeholder="patient@example.com", key=f"email_{index}")
                            if st.button("SEND EMAIL", key=f"send_{index}"):
                                if st.session_state.email_user and st.session_state.email_pass:
                                    with st.spinner("Sending..."):
                                        success, msg = email_client.send_email(
                                            st.session_state.email_user,
                                            st.session_state.email_pass,
                                            recipient,
                                            f"Prescription for {row['Patient Name']}",
                                            "Please find attached your digital prescription.",
                                            pdf_data,
                                            f"{row['Patient Name']}_Rx.pdf"
                                        )
                                        if success: st.success("SENT")
                                        else: st.error(msg)
                                else:
                                    st.error("Configure Gmail in Settings first.")

                    with c_del:
                        if st.button("DELETE", key=f"del_{index}", type="primary", use_container_width=True):
                            database.delete_record(index)
                            st.rerun()
        else:
            st.info("NO RECORDS FOUND.")

    # 3. VIEW: ANALYTICS
    elif menu == "ANALYTICS DASHBOARD":
        st.markdown("<h3 style='font-family: Inter; font-weight: 600;'>CLINIC ANALYTICS</h3>", unsafe_allow_html=True)
        df = database.load_data()
        
        if not df.empty:
            # FIX: Sort by string date to ensure correct counting & display
            daily_counts = df['Date'].astype(str).value_counts().reset_index()
            daily_counts.columns = ['DATE', 'PATIENTS TREATED']
            daily_counts = daily_counts.sort_values('DATE', ascending=False)
            
            st.markdown("##### 📅 PATIENTS TREATED (DAILY LOG)")
            st.dataframe(daily_counts, use_container_width=True, hide_index=True)
        else:
            st.warning("INSUFFICIENT DATA.")

    # 4. VIEW: SETTINGS
    elif menu == "SETTINGS":
        st.markdown("<h3 style='font-family: Inter; font-weight: 600;'>TERMINAL SETTINGS</h3>", unsafe_allow_html=True)
        
        def save_settings():
            data = {}
            # Read existing
            if os.path.exists(SETTINGS_FILE):
                with open(SETTINGS_FILE, "r") as f:
                    try: data = json.load(f)
                    except: pass
            
            # Update with current session state
            data["email_user"] = st.session_state.email_user
            data["email_pass"] = st.session_state.email_pass
            data["text_y_offset"] = st.session_state.text_y_offset
            data["saved_doctor_name"] = st.session_state.doctor_name
            
            with open(SETTINGS_FILE, "w") as f:
                json.dump(data, f)
            st.toast("SETTINGS SAVED SUCCESSFULLY")

        # LETTERHEAD SECTION
        with st.expander("🏥 DIGITAL LETTERHEAD", expanded=True):
            if os.path.exists("custom_letterhead.png"):
                st.success("✅ ACTIVE LETTERHEAD LOADED")
                st.image("custom_letterhead.png", width=200)
            
            uploaded_file = st.file_uploader("UPLOAD NEW LETTERHEAD", type=['png', 'jpg', 'jpeg'])
            if uploaded_file:
                with open("custom_letterhead.png", "wb") as f:
                    f.write(uploaded_file.getbuffer())
                st.rerun()

            st.markdown("---")
            st.caption("Adjust text starting position (Vertical Offset)")
            st.session_state.text_y_offset = st.slider("OFFSET", 50, 600, st.session_state.text_y_offset)

        # GMAIL SECTION
        with st.expander("📧 GMAIL CREDENTIALS", expanded=True):
            st.caption("Required for the 'Share on Gmail' feature.")
            st.session_state.email_user = st.text_input("Gmail Address", st.session_state.email_user)
            st.session_state.email_pass = st.text_input("App Password", st.session_state.email_pass, type="password")

        # SAVE BUTTON
        if st.button("SAVE ALL SETTINGS", type="primary"):
            save_settings()