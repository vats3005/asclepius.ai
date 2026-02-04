import streamlit as st
import json
import os

SETTINGS_FILE = "clinic_settings.json"

def init_session():
    """Initializes session state and checks for saved login."""
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False
    if "doctor_name" not in st.session_state:
        st.session_state.doctor_name = ""

    # AUTO-LOGIN CHECK
    if not st.session_state.authenticated:
        if os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, "r") as f:
                    data = json.load(f)
                    saved_name = data.get("saved_doctor_name", "")
                    if saved_name:
                        st.session_state.doctor_name = saved_name
                        st.session_state.authenticated = True
            except:
                pass

def check_login():
    """Displays login screen if not authenticated."""
    if st.session_state.authenticated:
        return True

    # LOGIN SCREEN
    st.markdown("<br><br><br>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1, 2, 1])
    
    with c2:
        st.markdown("""
            <div style="text-align: center; margin-bottom: 30px;">
                <div style="display: inline-flex; justify-content: center; align-items: center; width: 60px; height: 60px; border: 2px solid #00D1FF; border-radius: 50%; box-shadow: 0 0 20px rgba(0,209,255,0.2);">
                    <span style="font-size: 30px;">⚕</span>
                </div>
                <h1 style="font-family: 'Inter'; font-weight: 800; letter-spacing: 2px; font-size: 24px; margin-top: 15px;">ASCLEPIUS.AI</h1>
            </div>
        """, unsafe_allow_html=True)
        
        with st.form("login_form"):
            name_input = st.text_input("ENTER DOCTOR NAME", placeholder="Dr. Who?")
            # CHANGED BUTTON LABEL HERE
            submitted = st.form_submit_button("LOGIN", use_container_width=True)
            
            if submitted and name_input:
                st.session_state.doctor_name = name_input
                st.session_state.authenticated = True
                
                # SAVE TO FILE
                data = {}
                if os.path.exists(SETTINGS_FILE):
                    try:
                        with open(SETTINGS_FILE, "r") as f:
                            data = json.load(f)
                    except: pass
                
                data["saved_doctor_name"] = name_input
                
                with open(SETTINGS_FILE, "w") as f:
                    json.dump(data, f)
                
                st.rerun()

    return False

def logout():
    """Clears session and saved file."""
    st.session_state.authenticated = False
    st.session_state.doctor_name = ""
    
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r") as f:
                data = json.load(f)
            if "saved_doctor_name" in data:
                del data["saved_doctor_name"] 
            with open(SETTINGS_FILE, "w") as f:
                json.dump(data, f)
        except: pass
        
    st.rerun()