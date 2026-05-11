# Orbo WhatsCRM

An automated backend system that integrates with the Meta WhatsApp Business API to capture and process incoming leads. It receives messages or images, extracts structured information (Name, Phone, Email, Company, Requirement) using AI, and logs the data into Google Sheets. 

## Features
- WhatsApp Webhook Integration: Processes incoming text and image messages.
- AI Lead Extraction: Uses Google Gemini for parsing unstructured text into structured JSON.
- OCR Support: Extracts text from image payloads via PyTesseract.
- Google Sheets Logging: Appends extracted data to a designated worksheet automatically.
- Automated Replies: Dispatches template messages upon successful data capture.
- Background Processing: Acknowledges webhooks immediately while processing payloads asynchronously to avoid timeouts.
- Fallback Mechanisms: Implements Regex and spaCy NLP extraction if the primary LLM is unavailable.

## Prerequisites
- Python 3.8+
- Tesseract-OCR installed on the host system.
- Meta WhatsApp Business API App with configured Webhooks.
- Google Cloud Service Account credentials with Sheets and Drive APIs enabled.
- Google Gemini API Key.

## Setup

1. Clone the repository and navigate to the project directory.

2. Create a virtual environment and install dependencies:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```
Note: Ensure `google-genai` is installed for the Gemini extractor, and download the spaCy English model using `python -m spacy download en_core_web_sm`.

3. Place your Google Service Account `credentials.json` file in the `src/` directory.

4. Create a `.env` file in the project root with the following configuration:
```ini
# WhatsApp API Configuration
WHATSAPP_VERIFY_TOKEN=your_webhook_verify_token
WHATSAPP_TOKEN=your_whatsapp_access_token
WHATSAPP_PHONE_NUMBER_ID=your_whatsapp_phone_number_id

# Google Sheets Configuration
GOOGLE_SHEET_NAME=Target_Spreadsheet_Name
GOOGLE_SHEET_URL=https://docs.google.com/spreadsheets/d/... # Optional
GOOGLE_WORKSHEET_NAME=Sheet1 # Optional

# AI Extraction
GEMINI_API_KEY=your_gemini_api_key
```

## Running the Application

1. Start the FastAPI server:
```bash
python src/main.py
```
The server will run on `http://0.0.0.0:8000`.

2. To expose the local server for webhook testing, use a tunneling service like ngrok:
```bash
ngrok http 8000
```

3. Configure your Meta App webhook settings to point to `https://<ngrok-domain>/webhook` and verify using the token specified in your `.env`. Subscribe to the `messages` event.

## Architecture Overview
- `src/main.py`: FastAPI application entry point; handles webhook verification and payload routing.
- `src/processor.py`: Orchestrates media downloads, data extraction, Sheets integration, and automated replies.
- `src/ai_extractor.py`: Handles OCR and text parsing using Gemini, with regex/NLP fallbacks.
- `src/sheets_integration.py`: Manages authentication and data appending to Google Sheets via `gspread`.
- `src/utils.py`: Shared utilities including network retry decorators.
