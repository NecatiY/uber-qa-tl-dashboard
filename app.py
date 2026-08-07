from fastapi import FastAPI, Request, Form, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from datetime import datetime, timedelta
import json
import csv
import io
from typing import Optional

from database import init_db, insert_audit, get_audits, insert_kpi, get_kpi_data, get_agents, add_agent, get_weekly_stats, get_agent_stats

app = FastAPI(title="Quality Audit Tracker")

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

@app.on_event("startup")
async def startup():
    init_db()

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    today = datetime.now()
    current_week = today.strftime("%Y-W%W")
    week_stats = get_weekly_stats(current_week)
    recent_audits = get_audits(week=current_week)[:10]
    agents = get_agents()
    
    return templates.TemplateResponse("index.html", {
        "request": request,
        "current_week": current_week,
        "stats": week_stats,
        "recent_audits": recent_audits,
        "agents": agents,
        "today": today.strftime("%Y-%m-%d"),
        "active_page": "dashboard"
    })

@app.get("/audit", response_class=HTMLResponse)
async def audit_form(request: Request):
    agents = get_agents()
    today = datetime.now()
    current_week = today.strftime("%Y-W%W")
    
    return templates.TemplateResponse("audit.html", {
        "request": request,
        "agents": agents,
        "current_week": current_week,
        "today": today.strftime("%Y-%m-%d"),
        "active_page": "audit"
    })

@app.post("/audit")
async def submit_audit(
    agent_name: str = Form(...),
    ticket_id: str = Form(...),
    audit_week: str = Form(...),
    audit_date: str = Form(...),
    contact_type: str = Form(""),
    ticket_link: str = Form(""),
    experience_score: int = Form(...),
    compliance_kb: float = Form(0),
    compliance_grammar: float = Form(0),
    compliance_process: float = Form(0),
    comment: str = Form("")
):
    avg_compliance = (compliance_kb + compliance_grammar + compliance_process) / 3
    
    audit = {
        "agent_name": agent_name,
        "ticket_id": ticket_id,
        "audit_week": audit_week,
        "audit_date": audit_date,
        "contact_type": contact_type,
        "ticket_link": ticket_link,
        "experience_score": experience_score,
        "compliance_score": round(avg_compliance, 2),
        "compliance_categories": {
            "kb_usage": compliance_kb,
            "grammar": compliance_grammar,
            "process": compliance_process
        },
        "comment": comment
    }
    
    insert_audit(audit)
    return RedirectResponse(url="/audit?success=true", status_code=303)

@app.get("/kpi", response_class=HTMLResponse)
async def kpi_form(request: Request):
    agents = get_agents()
    return templates.TemplateResponse("kpi.html", {
        "request": request,
        "agents": agents,
        "today": datetime.now().strftime("%Y-%m-%d"),
        "active_page": "kpi"
    })

@app.post("/kpi")
async def submit_kpi(
    date: str = Form(...),
    agent_name: str = Form(...),
    tph: Optional[float] = Form(None),
    csat: Optional[float] = Form(None),
    npv: Optional[float] = Form(None),
    atrr: Optional[float] = Form(None),
    dsat_count: int = Form(0)
):
    kpi = {
        "date": date,
        "agent_name": agent_name,
        "tph": tph,
        "csat": csat,
        "npv": npv,
        "atrr": atrr,
        "dsat_count": dsat_count,
        "source": "manual"
    }
    
    insert_kpi(kpi)
    return RedirectResponse(url="/kpi?success=true", status_code=303)

@app.post("/kpi/upload")
async def upload_kpi_csv(file: UploadFile = File(...)):
    content = await file.read()
    text = content.decode('utf-8')
    csv_reader = csv.DictReader(io.StringIO(text))
    
    count = 0
    for row in csv_reader:
        try:
            kpi = {
                "date": row.get("date", datetime.now().strftime("%Y-%m-%d")),
                "agent_name": row.get("agent_name", row.get("Agent", "")),
                "tph": float(row.get("tph", row.get("TPH", 0))),
                "csat": float(row.get("csat", row.get("CSAT", 0))),
                "npv": float(row.get("npv", row.get("NPV", 0))),
                "atrr": float(row.get("atrr", row.get("ATRR", 0))),
                "dsat_count": int(row.get("dsat_count", row.get("DSAT", 0))),
                "source": "domo"
            }
            insert_kpi(kpi)
            count += 1
        except Exception as e:
            continue
    
    return RedirectResponse(url=f"/kpi?uploaded={count}", status_code=303)

@app.get("/reports", response_class=HTMLResponse)
async def reports(request: Request, week: Optional[str] = None, agent: Optional[str] = None):
    if not week:
        week = datetime.now().strftime("%Y-W%W")
    
    stats = get_weekly_stats(week)
    audits = get_audits(week=week, agent=agent)
    agents = get_agents()
    kpi_data = get_kpi_data()
    
    return templates.TemplateResponse("reports.html", {
        "request": request,
        "week": week,
        "stats": stats,
        "audits": audits,
        "agents": agents,
        "selected_agent": agent,
        "kpi_data": kpi_data[:30],
        "active_page": "reports"
    })

@app.get("/api/stats")
async def api_stats(week: Optional[str] = None):
    if not week:
        week = datetime.now().strftime("%Y-W%W")
    return get_weekly_stats(week)

@app.get("/api/audits")
async def api_audits(week: Optional[str] = None, agent: Optional[str] = None):
    return get_audits(week=week, agent=agent)

@app.post("/agent")
async def add_agent_endpoint(name: str = Form(...), team: str = Form("")):
    add_agent(name, team if team else None)
    return RedirectResponse(url="/audit", status_code=303)

@app.get("/export/excel")
async def export_excel(week: Optional[str] = None):
    from openpyxl import Workbook
    
    if not week:
        week = datetime.now().strftime("%Y-W%W")
    
    audits = get_audits(week=week)
    
    wb = Workbook()
    ws = wb.active
    ws.title = f"Week {week}"
    
    headers = ["Agent Name", "Ticket ID", "Week", "Date", "Contact Type", 
               "Ticket Link", "Experience (1-3)", "Compliance %", "KB Usage %", 
               "Grammar %", "Process %", "Comment"]
    ws.append(headers)
    
    for audit in audits:
        cats = audit.get("compliance_categories", {})
        if isinstance(cats, str):
            cats = json.loads(cats)
        
        ws.append([
            audit["agent_name"],
            audit["ticket_id"],
            audit["audit_week"],
            audit["audit_date"],
            audit["contact_type"],
            audit["ticket_link"],
            audit["experience_score"],
            audit["compliance_score"],
            cats.get("kb_usage", 0),
            cats.get("grammar", 0),
            cats.get("process", 0),
            audit["comment"]
        ])
    
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    
    from fastapi.responses import StreamingResponse
    return StreamingResponse(
        io.BytesIO(output.getvalue()),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=audit_{week}.xlsx"}
    )

@app.get("/settings", response_class=HTMLResponse)
async def settings(request: Request):
    return templates.TemplateResponse("settings.html", {
        "request": request,
        "active_page": "settings"
    })

@app.post("/settings/google-sheets")
async def setup_google_sheets(
    spreadsheet_id: str = Form(...),
    credentials_file: str = Form("")
):
    from google_sheets import GoogleSheetsIntegration
    
    try:
        gs = GoogleSheetsIntegration(credentials_file if credentials_file else None)
        if gs.is_connected():
            return RedirectResponse(url="/settings?success=connected", status_code=303)
        else:
            return RedirectResponse(url="/settings?error=auth_failed", status_code=303)
    except Exception as e:
        return RedirectResponse(url=f"/settings?error={str(e)}", status_code=303)

@app.post("/export/google-sheets")
async def export_to_google_sheets(
    spreadsheet_id: str = Form(...),
    sheet_name: str = Form("Audits"),
    week: Optional[str] = None
):
    from google_sheets import GoogleSheetsIntegration
    
    try:
        gs = GoogleSheetsIntegration()
        if not gs.is_connected():
            return RedirectResponse(url="/settings?error=not_connected", status_code=303)
        
        if not week:
            week = datetime.now().strftime("%Y-W%W")
        
        audits = get_audits(week=week)
        count = gs.push_audits(spreadsheet_id, sheet_name, audits)
        
        return RedirectResponse(url=f"/reports?exported={count}", status_code=303)
    except Exception as e:
        return RedirectResponse(url=f"/reports?error={str(e)}", status_code=303)

@app.post("/export/kpi-to-sheets")
async def export_kpi_to_sheets(
    spreadsheet_id: str = Form(...),
    sheet_name: str = Form("KPI Data")
):
    from google_sheets import GoogleSheetsIntegration
    
    try:
        gs = GoogleSheetsIntegration()
        if not gs.is_connected():
            return RedirectResponse(url="/settings?error=not_connected", status_code=303)
        
        kpi_data = get_kpi_data()
        count = gs.push_kpi_data(spreadsheet_id, sheet_name, kpi_data)
        
        return RedirectResponse(url=f"/kpi?exported={count}", status_code=303)
    except Exception as e:
        return RedirectResponse(url=f"/kpi?error={str(e)}", status_code=303)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
