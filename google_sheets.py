import gspread
from oauth2client.service_account import ServiceAccountCredentials
from typing import List, Dict, Optional
import json
import os

SCOPES = [
    'https://spreadsheets.google.com/feeds',
    'https://www.googleapis.com/auth/drive'
]

class GoogleSheetsIntegration:
    def __init__(self, credentials_file: str = None):
        self.credentials_file = credentials_file or os.path.join(
            os.path.dirname(__file__), 'credentials.json'
        )
        self.client = None
        self._authenticate()
    
    def _authenticate(self):
        try:
            if os.path.exists(self.credentials_file):
                creds = ServiceAccountCredentials.from_json_keyfile_name(
                    self.credentials_file, SCOPES
                )
                self.client = gspread.authorize(creds)
                print("✓ Google Sheets authenticated successfully")
            else:
                print("⚠ Credentials file not found. Google Sheets integration disabled.")
                print(f"  Expected at: {self.credentials_file}")
        except Exception as e:
            print(f"✗ Authentication failed: {e}")
    
    def is_connected(self) -> bool:
        return self.client is not None
    
    def open_spreadsheet(self, spreadsheet_id: str):
        if not self.client:
            raise Exception("Google Sheets not authenticated")
        return self.client.open_by_key(spreadsheet_id)
    
    def push_audits(self, spreadsheet_id: str, sheet_name: str, audits: List[Dict]):
        if not self.client:
            raise Exception("Google Sheets not authenticated")
        
        spreadsheet = self.open_spreadsheet(spreadsheet_id)
        
        try:
            worksheet = spreadsheet.worksheet(sheet_name)
        except gspread.exceptions.WorksheetNotFound:
            worksheet = spreadsheet.add_worksheet(title=sheet_name, rows=1000, cols=20)
        
        headers = [
            "Agent Name", "Ticket ID", "Audit Week", "Audit Date", 
            "Contact Type", "Ticket Link", "Experience (1-3)", 
            "Compliance %", "KB Usage %", "Grammar %", "Process %", "Comment"
        ]
        
        existing_data = worksheet.get_all_values()
        if not existing_data or existing_data[0] != headers:
            worksheet.clear()
            worksheet.append_row(headers)
        
        rows = []
        for audit in audits:
            cats = audit.get("compliance_categories", {})
            if isinstance(cats, str):
                cats = json.loads(cats)
            
            row = [
                audit.get("agent_name", ""),
                audit.get("ticket_id", ""),
                audit.get("audit_week", ""),
                audit.get("audit_date", ""),
                audit.get("contact_type", ""),
                audit.get("ticket_link", ""),
                audit.get("experience_score", ""),
                audit.get("compliance_score", ""),
                cats.get("kb_usage", ""),
                cats.get("grammar", ""),
                cats.get("process", ""),
                audit.get("comment", "")
            ]
            rows.append(row)
        
        if rows:
            worksheet.append_rows(rows)
        
        return len(rows)
    
    def push_kpi_data(self, spreadsheet_id: str, sheet_name: str, kpi_data: List[Dict]):
        if not self.client:
            raise Exception("Google Sheets not authenticated")
        
        spreadsheet = self.open_spreadsheet(spreadsheet_id)
        
        try:
            worksheet = spreadsheet.worksheet(sheet_name)
        except gspread.exceptions.WorksheetNotFound:
            worksheet = spreadsheet.add_worksheet(title=sheet_name, rows=1000, cols=10)
        
        headers = ["Date", "Agent Name", "TPH", "CSAT", "NPV", "ATRR", "DSAT Count", "Source"]
        
        existing_data = worksheet.get_all_values()
        if not existing_data or existing_data[0] != headers:
            worksheet.clear()
            worksheet.append_row(headers)
        
        rows = []
        for kpi in kpi_data:
            row = [
                kpi.get("date", ""),
                kpi.get("agent_name", ""),
                kpi.get("tph", ""),
                kpi.get("csat", ""),
                kpi.get("npv", ""),
                kpi.get("atrr", ""),
                kpi.get("dsat_count", ""),
                kpi.get("source", "manual")
            ]
            rows.append(row)
        
        if rows:
            worksheet.append_rows(rows)
        
        return len(rows)
    
    def get_sheet_data(self, spreadsheet_id: str, sheet_name: str) -> List[Dict]:
        if not self.client:
            raise Exception("Google Sheets not authenticated")
        
        spreadsheet = self.open_spreadsheet(spreadsheet_id)
        worksheet = spreadsheet.worksheet(sheet_name)
        
        return worksheet.get_all_records()

def get_google_sheets_client():
    return GoogleSheetsIntegration()
