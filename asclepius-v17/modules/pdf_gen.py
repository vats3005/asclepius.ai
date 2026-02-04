from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.utils import simpleSplit
from PIL import Image, ImageOps
import io
import json
import os
from datetime import datetime

SETTINGS_FILE = "clinic_settings.json"
CUSTOM_LETTERHEAD = "custom_letterhead.png"

def smart_crop(image_path):
    """Auto-crops the white paper background"""
    try:
        img = Image.open(image_path)
        img = ImageOps.exif_transpose(img)
        gray = img.convert("L")
        bbox = gray.point(lambda p: 255 if p > 210 else 0).getbbox()
        if bbox:
            cropped = img.crop(bbox)
            if cropped.width > 200 and cropped.height > 200:
                return cropped
        return img
    except:
        return Image.open(image_path)

def draw_wrapped_text(c, text, x, y, max_width, font_name, font_size, line_spacing=14):
    """
    Splits long text into multiple lines to fit within max_width.
    Returns the new Y position after drawing.
    """
    c.setFont(font_name, font_size)
    lines = simpleSplit(text, font_name, font_size, max_width)
    for line in lines:
        c.drawString(x, y, line)
        y -= line_spacing
    return y

def create_pdf(doctor_name, patient_name, age, diagnosis_body, notes, vitals):
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    
    # --- CONFIGURATION ---
    left_margin = 2.5 * cm
    right_margin = width - 2.5 * cm
    # Total printable width
    printable_width = width - 5.0 * cm 
    
    # --- 1. BACKGROUND LAYER ---
    text_start_y = height - 6.5 * cm 
    has_custom_bg = False

    if os.path.exists(CUSTOM_LETTERHEAD):
        try:
            clean_img = smart_crop(CUSTOM_LETTERHEAD)
            clean_img_path = "temp_clean_bg.jpg"
            clean_img.save(clean_img_path)
            
            img_w, img_h = clean_img.size
            aspect = img_h / float(img_w)
            draw_height = width * aspect
            c.drawImage(clean_img_path, 0, height - draw_height, width=width, height=draw_height)
            has_custom_bg = True
            
            if os.path.exists(SETTINGS_FILE):
                with open(SETTINGS_FILE, "r") as f:
                    data = json.load(f)
                    user_offset = data.get("text_y_offset", 200)
                    if user_offset < 100: user_offset = 100
                    text_start_y = height - (user_offset / 28.35) * cm 
        except:
            pass

    # --- 2. FALLBACK HEADER ---
    if not has_custom_bg:
        c.setFont("Helvetica-Bold", 24)
        c.setFillColor(colors.black)
        c.drawCentredString(width/2, height-2.5*cm, "ASCLEPIUS CLINIC")
        c.setLineWidth(1)
        c.setStrokeColor(colors.black)
        c.line(1.5*cm, height-4.0*cm, width-1.5*cm, height-4.0*cm)
        c.setFont("Helvetica-Bold", 12)
        c.drawString(left_margin, height-5.0*cm, f"Dr. {doctor_name}")
        text_start_y = height - 6.5 * cm

    current_y = text_start_y

    # --- 3. PATIENT IDENTITY ---
    date_str = datetime.now().strftime("%d %b, %Y")
    c.setFont("Helvetica-Bold", 10)
    c.setFillColor(colors.black)
    c.drawRightString(right_margin, current_y + 0.5*cm, f"Date: {date_str}")

    c.setFont("Helvetica-Bold", 14)
    c.drawString(left_margin, current_y, f"{patient_name}")
    
    c.setFont("Helvetica", 11)
    c.setFillColor(colors.black) 
    c.drawString(left_margin, current_y - 0.6 * cm, f"{age} Years  |  Male/Female") 
    
    # --- 4. VITALS RIBBON ---
    current_y -= 1.8 * cm
    c.setLineWidth(0.5)
    c.setStrokeColor(colors.black)
    c.line(left_margin, current_y + 0.5*cm, right_margin, current_y + 0.5*cm) 
    c.line(left_margin, current_y - 0.5*cm, right_margin, current_y - 0.5*cm)
    
    def draw_vital_box(label, value, x_start, box_width):
        center_x = x_start + (box_width / 2)
        c.setFont("Helvetica", 8)
        c.setFillColor(colors.black) 
        c.drawCentredString(center_x, current_y + 0.15*cm, label.upper())
        c.setFont("Helvetica-Bold", 11)
        c.drawCentredString(center_x, current_y - 0.3*cm, value)

    box_w = printable_width / 4
    draw_vital_box("BP", vitals.get('BP', '--'), left_margin, box_w)
    draw_vital_box("Pulse", f"{vitals.get('Pulse', '--')} bpm", left_margin + box_w, box_w)
    draw_vital_box("Weight", f"{vitals.get('Weight', '--')} kg", left_margin + box_w*2, box_w)
    draw_vital_box("Temp", f"{vitals.get('Temp', '--')} F", left_margin + box_w*3, box_w)

    # --- 5. CLINICAL CONTENT ---
    current_y -= 1.5 * cm
    lines = diagnosis_body.split('\n')
    c.setFillColor(colors.black)
    
    # Column Setup
    col_med_name = left_margin + 0.8 * cm
    col_med_dose = left_margin + 7.5 * cm  # Moved right for separation
    # Calculate widths for wrapping
    width_col_1 = 6.5 * cm
    width_col_2 = width - col_med_dose - 2.5*cm

    for line in lines:
        line = line.strip()
        if not line: continue
        
        # Check page break
        if current_y < 3 * cm:
            c.showPage()
            current_y = height - 3 * cm

        # A. DIAGNOSIS
        if "diagnosis:" in line.lower():
            current_y -= 0.5*cm
            c.setFont("Helvetica-Bold", 11)
            c.drawString(left_margin, current_y, "DIAGNOSIS:")
            try: content = line.split(":", 1)[1].strip()
            except: content = ""
            # Wrap content if long
            current_y = draw_wrapped_text(c, content, left_margin + 3*cm, current_y, width - (left_margin + 3*cm) - 2.5*cm, "Helvetica", 11)
            current_y -= 0.5 * cm

        # B. RX SYMBOL
        elif line.lower().strip() in ["rx", "rx:"]:
            current_y -= 0.5 * cm
            c.setFont("Times-Bold", 26)
            c.drawString(left_margin, current_y, "Rx")
            current_y -= 1.0 * cm

        # C. MEDICINES
        elif line.startswith("-"):
            content = line[1:].strip()
            # Bullet
            c.setFont("Helvetica", 14)
            c.drawString(left_margin, current_y - 2, "•")
            
            if ":" in content:
                parts = content.split(":", 1)
                med_name = parts[0].strip()
                med_instr = parts[1].strip()
                
                # Draw Name (Bold) - Single line assumed usually, but let's be safe
                c.setFont("Helvetica-Bold", 11)
                c.drawString(col_med_name, current_y, med_name)
                
                # Draw Instructions (Wrapped)
                new_y = draw_wrapped_text(c, med_instr, col_med_dose, current_y, width_col_2, "Helvetica", 11)
                
                # Update Y based on how many lines instructions took
                # But med_name might have been 1 line. We take the lower Y.
                current_y = new_y 
            else:
                # Fallback
                current_y = draw_wrapped_text(c, content, col_med_name, current_y, printable_width, "Helvetica", 11)
                
            current_y -= 0.8 * cm 

        # D. GENERIC TEXT
        else:
            current_y = draw_wrapped_text(c, line, left_margin, current_y, printable_width, "Helvetica", 11)
            current_y -= 0.2 * cm

    # --- 6. NOTES (Wrapped Block) ---
    if notes.strip():
        current_y -= 1.0 * cm
        c.setFont("Helvetica-Bold", 10)
        c.drawString(left_margin, current_y, "CLINICAL NOTES:")
        current_y -= 0.5 * cm
        
        # WRAP THE NOTES
        current_y = draw_wrapped_text(c, notes, left_margin, current_y, printable_width, "Helvetica", 10)

    # --- 7. FOOTER ---
    if not has_custom_bg:
        c.setLineWidth(0.5)
        c.setStrokeColor(colors.black)
        c.line(left_margin, 3 * cm, right_margin, 3 * cm)
        c.setFont("Helvetica", 8)
        c.setFillColor(colors.black)
        c.drawCentredString(width / 2, 2.5 * cm, "Digitally Signed. Generated via Asclepius AI.")

    c.showPage()
    c.save()
    buffer.seek(0)
    return buffer