import pandas as pd
import os
from datetime import datetime
from modules.utils import clean_text_forcefully

DB_FILE = "patient_records.csv"
COLUMNS = ["Date", "Time", "Doctor", "Patient Name", "Age", "Diagnosis", "Full_Prescription", "Doctors_Notes", "BP", "Pulse", "Weight", "Temp"]

def load_data():
    if not os.path.exists(DB_FILE):
        return pd.DataFrame(columns=COLUMNS)
    df = pd.read_csv(DB_FILE)
    # Ensure all columns exist
    for col in COLUMNS:
        if col not in df.columns: df[col] = "--"
    # Clean text columns on load
    for col in ["Patient Name", "Diagnosis", "Full_Prescription", "Doctors_Notes"]:
        df[col] = df[col].astype(str).apply(clean_text_forcefully)
    return df.sort_values(by=["Date", "Time"], ascending=[False, False])

def save_data(doctor, name, age, diagnosis, full_text, notes, bp, pulse, weight, temp):
    df = load_data()
    new_entry = pd.DataFrame({
        "Date": [datetime.now().strftime("%Y-%m-%d")],
        "Time": [datetime.now().strftime("%H:%M")],
        "Doctor": [doctor],
        "Patient Name": [name], "Age": [age], "Diagnosis": [diagnosis],
        "Full_Prescription": [full_text], "Doctors_Notes": [notes],
        "BP": [bp], "Pulse": [pulse], "Weight": [weight], "Temp": [temp]
    })
    df = pd.concat([df, new_entry], ignore_index=True)
    df.to_csv(DB_FILE, index=False)

def delete_record(index):
    df = load_data()
    df = df.drop(index)
    df.to_csv(DB_FILE, index=False)