import os
import csv
import smtplib
import getpass
import socket
import time
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from PIL import Image, ImageDraw, ImageFont
import re
from datetime import datetime

# ========== CONFIGURATION ==========
class Config:
    # File paths (use relative paths)
    TEMPLATE_IMAGE =r"C:\Users\MAGANTI PRASAD\OneDrive\Attachments\Desktop\ct_2\certificate_template.png"
    CSV_FILE =r"C:\Users\MAGANTI PRASAD\OneDrive\Attachments\Desktop\ct_2\partipation.csv"
    OUTPUT_FOLDER = "certificates"
    LOG_FILE = "certificate_log.txt"
    
    # Certificate design
    PAGE_SIZE = (1200, 850)
    BG_COLOR = (248, 240, 227)  # Parchment
    TEXT_COLOR = (0, 0, 0)
    BORDER_COLOR = (101, 67, 33)
    
    # Email settings
    SMTP_SERVERS = [
        {"host": "smtp.gmail.com", "port": 587, "ssl": False},
        {"host": "smtp.gmail.com", "port": 465, "ssl": True},
        {"host": "smtp.office365.com", "port": 587, "ssl": False}  # Outlook fallback
    ]
    TIMEOUT = 10
    MAX_RETRIES = 2

def setup_environment():
    """Create required directories"""
    os.makedirs(Config.OUTPUT_FOLDER, exist_ok=True)

def validate_email(email):
    """Basic email validation"""
    return bool(re.match(r'^[\w\.-]+@[\w\.-]+\.\w+$', email))

def log(message, error=False):
    """Log messages with timestamp"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"[{timestamp}] {message}"
    print(entry)
    with open(Config.LOG_FILE, "a") as f:
        f.write(entry + "\n")
    if error:
        raise SystemExit(1)

def load_font(size=40, bold=False):
    """Load font with system fallback"""
    try:
        font_path = "arialbd.ttf" if bold else "arial.ttf"
        return ImageFont.truetype(font_path, size)
    except:
        return ImageFont.load_default().font_variant(size=size)

# ========== CERTIFICATE GENERATION ==========
def create_template():
    """Generate certificate template if missing"""
    try:
        img = Image.new('RGB', Config.PAGE_SIZE, Config.BG_COLOR)
        draw = ImageDraw.Draw(img)
        
        # Border
        margin = 50
        draw.rectangle([
            margin, margin,
            Config.PAGE_SIZE[0]-margin, Config.PAGE_SIZE[1]-margin
        ], outline=Config.BORDER_COLOR, width=10)
        
        # Header
        draw.text(
            (Config.PAGE_SIZE[0]//2, 150),
            "CERTIFICATE OF PARTICIPATION",
            fill=Config.BORDER_COLOR,
            font=load_font(60, bold=True),
            anchor="mm"
        )
        
        # Footer
        draw.text(
            (Config.PAGE_SIZE[0]//2, Config.PAGE_SIZE[1]-100),
            f"Awarded on: {datetime.now().strftime('%B %d, %Y')}",
            fill=Config.BORDER_COLOR,
            font=load_font(20),
            anchor="mm"
        )
        
        img.save(Config.TEMPLATE_IMAGE)
        return True
    except Exception as e:
        log(f"Failed to create template: {str(e)}", error=True)

def generate_certificate(name, email, college):
    """Create personalized certificate"""
    try:
        if not os.path.exists(Config.TEMPLATE_IMAGE):
            create_template()
            
        img = Image.open(Config.TEMPLATE_IMAGE)
        draw = ImageDraw.Draw(img)
        
        # Participant details
        details = [
            (Config.PAGE_SIZE[0]//2, 350, f"Name: {name}"),
            (Config.PAGE_SIZE[0]//2, 420, f"Email: {email}"),
            (Config.PAGE_SIZE[0]//2, 490, f"Institution: {college}")
        ]
        
        for x, y, text in details:
            draw.text((x, y), text, font=load_font(40), fill=Config.TEXT_COLOR, anchor="mm")
        
        # Save certificate
        filename = f"{name.replace(' ', '_')}_{email.split('@')[0]}.png"
        output_path = os.path.join(Config.OUTPUT_FOLDER, filename)
        img.save(output_path, quality=95)
        return output_path
    except Exception as e:
        log(f"Failed to generate certificate for {name}: {str(e)}")
        return None

# ========== EMAIL SYSTEM ==========
def test_email_connection(email, password):
    """Test all available SMTP options"""
    for server in Config.SMTP_SERVERS:
        try:
            if server['ssl']:
                with smtplib.SMTP_SSL(
                    server['host'],
                    server['port'],
                    timeout=Config.TIMEOUT
                ) as smtp:
                    smtp.login(email, password)
                    return server
            else:
                with smtplib.SMTP(
                    server['host'],
                    server['port'],
                    timeout=Config.TIMEOUT
                ) as smtp:
                    smtp.starttls()
                    smtp.login(email, password)
                    return server
        except Exception as e:
            continue
    return None

def send_email(sender_email, password, recipient, name, cert_path, smtp_config):
    """Send email with retry logic"""
    for attempt in range(Config.MAX_RETRIES):
        try:
            msg = MIMEMultipart()
            msg['From'] = sender_email
            msg['To'] = recipient
            msg['Subject'] = "Your Certificate of Participation"
            msg.attach(MIMEText(
                f"Dear {name},\n\nPlease find your certificate attached.\n\n"
                "Best regards,\nCertificate Team"
            ))
            
            with open(cert_path, "rb") as f:
                part = MIMEApplication(f.read(), Name=os.path.basename(cert_path))
                part['Content-Disposition'] = f'attachment; filename="{os.path.basename(cert_path)}"'
                msg.attach(part)
            
            if smtp_config['ssl']:
                with smtplib.SMTP_SSL(
                    smtp_config['host'],
                    smtp_config['port'],
                    timeout=Config.TIMEOUT
                ) as smtp:
                    smtp.login(sender_email, password)
                    smtp.send_message(msg)
            else:
                with smtplib.SMTP(
                    smtp_config['host'],
                    smtp_config['port'],
                    timeout=Config.TIMEOUT
                ) as smtp:
                    smtp.starttls()
                    smtp.login(sender_email, password)
                    smtp.send_message(msg)
            return True
        except Exception as e:
            time.sleep(2)
            continue
    return False

# ========== MAIN PROGRAM ==========
def get_email_credentials():
    """Get valid email credentials"""
    print("\n=== EMAIL SETUP ===")
    print("For Gmail users:")
    print("1. Enable 2-Step Verification")
    print("2. Create App Password (select 'Mail' and 'Windows Computer')")
    print("3. Use the 16-character password below\n")
    
    while True:
        email = input("Your email address: ").strip().lower()
        if validate_email(email):
            break
        print("Please enter a valid email address")
    
    return email, getpass.getpass("Your email password/app password: ")

def process_participants(sender_email, password, smtp_config):
    """Process all participants in CSV"""
    if not os.path.exists(Config.CSV_FILE):
        log(f"Error: Missing CSV file at {os.path.abspath(Config.CSV_FILE)}", error=True)
    
    successful = failed = 0
    
    with open(Config.CSV_FILE, encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            name = row.get('Name', '').strip()
            email = row.get('Email', '').strip().lower()
            college = row.get('CollegeName', '').strip()
            roll_no = row.get('RollNo', '').strip()
            constituency = row.get('Constituency', '').strip()

            if not all([name, email, college, roll_no, constituency]):
                log(f"Skipping incomplete record: {name or 'No name'}")
                failed += 1
                continue
            
            if not validate_email(email):
                log(f"Invalid email for {name}: {email}")
                failed += 1
                continue
            
            cert_path = generate_certificate(name, email, college)
            if not cert_path:
                failed += 1
                continue
            
            if send_email(sender_email, password, email, name, cert_path, smtp_config):
                log(f"Sent certificate to {name} at {email}")
                successful += 1
            else:
                log(f"Failed to send to {email}")
                failed += 1
    
    return successful, failed

def main():
    """Program entry point"""
    setup_environment()
    log("Certificate generation system started")
    
    # Get credentials
    sender_email, password = get_email_credentials()
    log("Testing email connection...")
    
    # Test SMTP connection
    smtp_config = test_email_connection(sender_email, password)
    if not smtp_config:
        log("\nERROR: Email authentication failed. Possible reasons:", error=True)
        log("- Incorrect email/password")
        log("- 2-Step Verification not enabled (for Gmail)")
        log("- App Password not generated (for Gmail)")
        log("- Network blocking SMTP ports")
        log("- Account security restrictions")
    
    log(f"Connected to {smtp_config['host']}:{smtp_config['port']}")
    
    # Process participants
    successful, failed = process_participants(sender_email, password, smtp_config)
    
    # Results
    log("\n=== RESULTS ===")
    log(f"Certificates generated: {successful + failed}")
    log(f"Successfully sent: {successful}")
    log(f"Failed: {failed}")
    log(f"Certificates saved in: {os.path.abspath(Config.OUTPUT_FOLDER)}")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        log(f"Fatal error: {str(e)}", error=True)