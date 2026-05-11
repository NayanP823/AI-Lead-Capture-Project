import os
import requests
from datetime import datetime
from dotenv import load_dotenv

from .ai_extractor import parse_lead_info, extract_from_image
from .sheets_integration import append_lead_to_sheet
from .utils import network_retry

load_dotenv()
WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN")
WHATSAPP_PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID")

@network_retry
def download_whatsapp_media(media_id: str) -> bytes:
    """Downloads an image from WhatsApp Meta API using the media_id"""
    if not WHATSAPP_TOKEN:
        print("Missing WHATSAPP_TOKEN in environment")
        return b""
        
    url = f"https://graph.facebook.com/v25.0/{media_id}"
    headers = {"Authorization": f"Bearer {WHATSAPP_TOKEN}"}
    
    # 1. Get the media URL from graph API
    res = requests.get(url, headers=headers)
    if res.status_code != 200:
        print(f"Failed to get media info: {res.text}")
        return b""
        
    media_url = res.json().get("url")
    if not media_url:
        return b""
        
    # 2. Download the actual media bytes
    img_res = requests.get(media_url, headers=headers)
    if img_res.status_code == 200:
        return img_res.content
    print(f"Failed to download image file. Status: {img_res.status_code}")
    return b""

@network_retry
def send_whatsapp_template(to_number: str, template_name: str = "hello_world", language_code: str = "en_US"):
    """Sends a template message via WhatsApp API."""
    if not WHATSAPP_TOKEN or not WHATSAPP_PHONE_NUMBER_ID:
        print("Missing WHATSAPP_TOKEN or WHATSAPP_PHONE_NUMBER_ID. Cannot send message.")
        return False
        
    url = f"https://graph.facebook.com/v25.0/{WHATSAPP_PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_TOKEN}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "messaging_product": "whatsapp",
        "to": to_number,
        "type": "template",
        "template": {
            "name": template_name,
            "language": {
                "code": language_code
            }
        }
    }
    
    try:
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()
        print(f"Successfully sent template '{template_name}' to {to_number}")
        return True
    except requests.exceptions.RequestException as e:
        print(f"Failed to send template message: {e}")
        if e.response is not None:
            print(e.response.text)
        return False


def process_whatsapp_message(message_data: dict):
    """
    Main orchestrator handling a single WhatsApp message object 
    from the webhook payload.
    """
    msg_type = message_data.get("type")
    sender_phone = message_data.get("from", "")
    
    lead_text = ""
    
    if msg_type == "text":
        lead_text = message_data.get("text", {}).get("body", "")
    elif msg_type == "image":
        media_id = message_data.get("image", {}).get("id")
        if media_id:
            image_bytes = download_whatsapp_media(media_id)
            if image_bytes:
                lead_text = extract_from_image(image_bytes)
                print(f"OCR Extracted Text: {lead_text}")
                
    if not lead_text:
        print(f"No usable text found in message {message_data.get('id')}.")
        return False
        
    # Run text through NLP and Regex pipelines
    lead_info = parse_lead_info(lead_text)
    
    # Fallback to sender's phone number if none detected in text
    if not lead_info.get("phone"):
        lead_info["phone"] = sender_phone
        
    lead_info["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lead_info["source"] = "WhatsApp"
        
    # Append the formulated json to Google Sheets
    success = append_lead_to_sheet(lead_info)
    
    # Auto-reply with the template if successfully saved to Google Sheets
    if success and sender_phone:
        send_whatsapp_template(to_number=sender_phone)
        
    return success
