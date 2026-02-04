import smtplib
from email.message import EmailMessage
import streamlit as st

def send_email(sender_email, sender_password, recipient_email, subject, body, pdf_buffer, pdf_filename):
    """Sends an email with the PDF attachment using Gmail SMTP."""
    try:
        msg = EmailMessage()
        msg['Subject'] = subject
        msg['From'] = sender_email
        msg['To'] = recipient_email
        msg.set_content(body)

        # Attach PDF
        pdf_data = pdf_buffer.getvalue()
        msg.add_attachment(pdf_data, maintype='application', subtype='pdf', filename=pdf_filename)

        # Connect to Gmail SMTP
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
            smtp.login(sender_email, sender_password)
            smtp.send_message(msg)
        
        return True, "Email sent successfully."
    except Exception as e:
        return False, f"Error: {str(e)}"