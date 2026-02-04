import streamlit as st
from groq import Groq
from modules.utils import clean_text_forcefully

def get_groq_client():
    try:
        return Groq(api_key=st.secrets["GROQ_API_KEY"])
    except:
        return Groq(api_key="YOUR_API_KEY_HERE")

def transcribe_and_extract(audio_file):
    client = get_groq_client()
    
    # 1. Transcribe (Speech to Text)
    # We use 'whisper-large-v3' which handles Hindi audio very well
    transcription = client.audio.transcriptions.create(
        file=("rec.wav", audio_file), 
        model="whisper-large-v3", 
        response_format="text"
    )
    
    # 2. Extract & Translate (Llama 3)
    # UPDATED: STRICT "ENGLISH ONLY" INSTRUCTIONS
    system_prompt = """
    You are an expert Medical Scribe and Translator. 
    Your input will be a doctor-patient conversation, often in Hindi or Hinglish.
    
    YOUR JOB:
    1. Translate every single word to PROFESSIONAL MEDICAL ENGLISH.
    2. NEVER output Hindi words (e.g., Do NOT write "Sar dard", write "Headache").
    3. Do NOT write "Pedu", write "Lower Abdomen" or "Pelvis".
    4. Do NOT write "Bukhaar", write "Fever".
    5. Convert local terms to clinical terms (e.g., "Dast" -> "Diarrhea").
    
    OUTPUT FORMAT (Strictly follow this):
    Name: [Patient Name in English]
    Age: [Age]
    BP: [Blood Pressure or '--']
    Pulse: [Pulse or '--']
    Weight: [Weight or '--']
    Temp: [Temp or '--']
    Diagnosis: [Medical Diagnosis in English, e.g., "Migraine", "Viral Fever"]
    Rx: 
    - [Medicine Name]: [Dosage] [Frequency] for [Duration]
    - [Medicine Name]: [Dosage] [Frequency] for [Duration]
    Notes: [Clinical findings in pure English]
    
    EXTRACT DATA FROM THIS TRANSCRIPT:
    """
    
    res = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": system_prompt}, 
            {"role": "user", "content": transcription}
        ],
        temperature=0.0 # Strict output, no creativity
    )
    
    return clean_text_forcefully(res.choices[0].message.content)