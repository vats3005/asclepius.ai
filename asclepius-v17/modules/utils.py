import re
import pandas as pd
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
import urllib.parse
import streamlit as st

def clean_text_forcefully(text):
    """
    Aggressively removes AI chatter and non-English characters 
    to prevent PDF crashes.
    """
    if not isinstance(text, str): return str(text)
    
    # 1. Remove specific AI phrases if they leak in
    text = re.sub(r'Here is the.*?:', '', text, flags=re.IGNORECASE)
    text = re.sub(r'Sure, I can.*', '', text, flags=re.IGNORECASE)
    text = re.sub(r'Based on the audio.*', '', text, flags=re.IGNORECASE)
    
    # 2. Convert to ASCII (Strips Hindi/Emoji) to prevent FPDF crash
    clean = text.encode('ascii', 'ignore').decode('ascii').strip()
    return clean

def clean_nan(val):
    """Converts empty data to a clean dash '--'"""
    if val is None or pd.isna(val) or str(val).lower() == 'nan': return "--"
    return str(val)

def send_email(sender, password, recipient, pdf_bytes, patient_name):
    try:
        msg = MIMEMultipart()
        msg['From'] = sender
        msg['To'] = recipient
        msg['Subject'] = f"Prescription for {patient_name}"
        msg.attach(MIMEText("Please find your medical prescription attached.", 'plain'))
        part = MIMEBase('application', 'octet-stream')
        part.set_payload(pdf_bytes)
        encoders.encode_base64(part)
        part.add_header('Content-Disposition', f"attachment; filename={patient_name}.pdf")
        msg.attach(part)
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender, password)
        server.sendmail(sender, recipient, msg.as_string())
        server.quit()
        return True, "Email Sent Successfully"
    except Exception as e:
        return False, str(e)

def get_whatsapp_link(phone, text):
    final_msg = f"*Prescription Summary*\n\n{text}\n\n_(Official PDF attached below)_"
    encoded = urllib.parse.quote(final_msg)
    return f"https://wa.me/{phone}?text={encoded}"
import urllib.parse

def url_encode(text):
    """Encodes text for URL parameters (like WhatsApp messages)"""
    return urllib.parse.quote(text)