import os
from typing import Optional

import gspread
from dotenv import load_dotenv
from google.oauth2.service_account import Credentials
from .utils import network_retry
import os
from dotenv import load_dotenv

# Force load .env from project root (code/)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_PATH = os.path.join(BASE_DIR, ".env")

load_dotenv(ENV_PATH)


# This file expects credentials.json to be inside src/
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CREDENTIALS_PATH = os.path.join(BASE_DIR, "credentials.json")

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


def get_client():
    if not os.path.exists(CREDENTIALS_PATH):
        raise FileNotFoundError(f"credentials.json not found at: {CREDENTIALS_PATH}")

    creds = Credentials.from_service_account_file(
        CREDENTIALS_PATH,
        scopes=SCOPES
    )
    return gspread.authorize(creds)


@network_retry
def get_google_sheet():
    """
    Returns the worksheet object to append data into.

    Placeholders to set:
    1) GOOGLE_SHEET_NAME in .env  -> your spreadsheet name
    2) GOOGLE_WORKSHEET_NAME in .env (optional) -> tab name inside the sheet
       If not set, it uses the first worksheet.
    """
    try:
        client = get_client()

        sheet_name = os.getenv("GOOGLE_SHEET_NAME")
        sheet_url = os.getenv("GOOGLE_SHEET_URL")
        worksheet_name = os.getenv("GOOGLE_WORKSHEET_NAME")

        if not sheet_name and not sheet_url:
            raise ValueError(
                "Set either GOOGLE_SHEET_NAME or GOOGLE_SHEET_URL in your .env file."
            )

        # Open spreadsheet
        if sheet_url:
            spreadsheet = client.open_by_url(sheet_url)
        else:
            spreadsheet = client.open(sheet_name)

        # Open worksheet/tab
        if worksheet_name:
            worksheet = spreadsheet.worksheet(worksheet_name)
        else:
            worksheet = spreadsheet.sheet1

        return worksheet

    except Exception as e:
        print(f"Error accessing Google Sheet: {e}")
        print("ENV DEBUG:", os.getenv("GOOGLE_SHEET_NAME"), os.getenv("GOOGLE_SHEET_URL"))
        return None


@network_retry
def append_lead_to_sheet(lead_data: dict):
    """
    Appends a new lead record to the Google Sheet.

    Expected dict keys:
    name, phone, email, company, requirement, source, timestamp
    """
    try:
        worksheet = get_google_sheet()
        if not worksheet:
            print("Failed to append row: Could not access Google worksheet.")
            return False

        row = [
            lead_data.get("name", ""),
            lead_data.get("phone", ""),
            lead_data.get("email", ""),
            lead_data.get("company", ""),
            lead_data.get("requirement", ""),
            lead_data.get("source", "WhatsApp"),
            lead_data.get("timestamp", ""),
        ]

        worksheet.append_row(row)
        print(f"Successfully appended lead: {lead_data.get('name', '')} - {lead_data.get('phone', '')}")
        return True

    except Exception as e:
        print(f"Failed to append row to Google Sheets: {e}")
