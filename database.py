import sqlite3
import json
from datetime import datetime
from typing import Optional, List, Dict
import os

DATABASE_PATH = os.path.join(os.path.dirname(__file__), "data", "audit.db")

def get_db():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS audits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        agent_name TEXT NOT NULL,
        ticket_id TEXT NOT NULL,
        audit_week TEXT NOT NULL,
        audit_date DATE NOT NULL,
        contact_type TEXT,
        ticket_link TEXT,
        experience_score INTEGER CHECK(experience_score >= 1 AND experience_score <= 3),
        compliance_score REAL CHECK(compliance_score >= 0 AND compliance_score <= 100),
        compliance_categories TEXT,
        comment TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS kpi_data (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date DATE NOT NULL,
        agent_name TEXT NOT NULL,
        tph REAL,
        csat REAL,
        npv REAL,
        atrr REAL,
        dsat_count INTEGER,
        source TEXT DEFAULT 'manual',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS agents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        team TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    conn.commit()
    conn.close()

def insert_audit(audit: Dict) -> int:
    conn = get_db()
    cursor = conn.cursor()
    
    compliance_categories = json.dumps(audit.get("compliance_categories", {}))
    
    cursor.execute("""
    INSERT INTO audits (agent_name, ticket_id, audit_week, audit_date, contact_type, 
                       ticket_link, experience_score, compliance_score, compliance_categories, comment)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        audit["agent_name"],
        audit["ticket_id"],
        audit["audit_week"],
        audit["audit_date"],
        audit.get("contact_type", ""),
        audit.get("ticket_link", ""),
        audit["experience_score"],
        audit["compliance_score"],
        compliance_categories,
        audit.get("comment", "")
    ))
    
    conn.commit()
    audit_id = cursor.lastrowid
    conn.close()
    return audit_id

def get_audits(week: Optional[str] = None, agent: Optional[str] = None, 
               start_date: Optional[str] = None, end_date: Optional[str] = None) -> List[Dict]:
    conn = get_db()
    cursor = conn.cursor()
    
    query = "SELECT * FROM audits WHERE 1=1"
    params = []
    
    if week:
        query += " AND audit_week = ?"
        params.append(week)
    if agent:
        query += " AND agent_name = ?"
        params.append(agent)
    if start_date:
        query += " AND audit_date >= ?"
        params.append(start_date)
    if end_date:
        query += " AND audit_date <= ?"
        params.append(end_date)
    
    query += " ORDER BY audit_date DESC, created_at DESC"
    
    cursor.execute(query, params)
    audits = [dict(row) for row in cursor.fetchall()]
    
    for audit in audits:
        if audit["compliance_categories"]:
            audit["compliance_categories"] = json.loads(audit["compliance_categories"])
    
    conn.close()
    return audits

def insert_kpi(kpi: Dict) -> int:
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
    INSERT INTO kpi_data (date, agent_name, tph, csat, npv, atrr, dsat_count, source)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        kpi["date"],
        kpi["agent_name"],
        kpi.get("tph"),
        kpi.get("csat"),
        kpi.get("npv"),
        kpi.get("atrr"),
        kpi.get("dsat_count", 0),
        kpi.get("source", "manual")
    ))
    
    conn.commit()
    kpi_id = cursor.lastrowid
    conn.close()
    return kpi_id

def get_kpi_data(start_date: Optional[str] = None, end_date: Optional[str] = None, 
                 agent: Optional[str] = None) -> List[Dict]:
    conn = get_db()
    cursor = conn.cursor()
    
    query = "SELECT * FROM kpi_data WHERE 1=1"
    params = []
    
    if start_date:
        query += " AND date >= ?"
        params.append(start_date)
    if end_date:
        query += " AND date <= ?"
        params.append(end_date)
    if agent:
        query += " AND agent_name = ?"
        params.append(agent)
    
    query += " ORDER BY date DESC"
    
    cursor.execute(query, params)
    kpis = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return kpis

def get_agents() -> List[Dict]:
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM agents ORDER BY name")
    agents = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return agents

def add_agent(name: str, team: Optional[str] = None) -> int:
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO agents (name, team) VALUES (?, ?)", (name, team))
        conn.commit()
        agent_id = cursor.lastrowid
    except sqlite3.IntegrityError:
        agent_id = None
    conn.close()
    return agent_id

def get_weekly_stats(week: str) -> Dict:
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
    SELECT 
        COUNT(*) as total_tickets,
        AVG(experience_score) as avg_experience,
        AVG(compliance_score) as avg_compliance,
        COUNT(DISTINCT agent_name) as unique_agents
    FROM audits 
    WHERE audit_week = ?
    """, (week,))
    
    stats = dict(cursor.fetchone())
    
    cursor.execute("""
    SELECT agent_name, 
           COUNT(*) as ticket_count,
           AVG(experience_score) as avg_exp,
           AVG(compliance_score) as avg_comp
    FROM audits 
    WHERE audit_week = ?
    GROUP BY agent_name
    """, (week,))
    
    stats["agent_breakdown"] = [dict(row) for row in cursor.fetchall()]
    
    conn.close()
    return stats

def get_agent_stats(agent_name: str, weeks: int = 4) -> List[Dict]:
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
    SELECT audit_week,
           COUNT(*) as ticket_count,
           AVG(experience_score) as avg_experience,
           AVG(compliance_score) as avg_compliance
    FROM audits 
    WHERE agent_name = ?
    GROUP BY audit_week
    ORDER BY audit_week DESC
    LIMIT ?
    """, (agent_name, weeks))
    
    stats = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return stats
