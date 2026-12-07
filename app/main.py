from __future__ import annotations
import os, uuid, sqlite3
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from datetime import date
from .db import connect, seed, DB_PATH, ensure_session
from .agents import Concierge
from .graph import route_message, LANGGRAPH_AVAILABLE
from .llm import is_llm_enabled
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

BASE=Path(__file__).resolve().parent
@asynccontextmanager
async def lifespan(app):
    con=connect(); seed(con); con.close()
    yield

app=FastAPI(title='Sahulat AI',version='1.0.0',description='Multi-agent everyday services concierge for FemHack 2026',lifespan=lifespan)
app.mount('/static',StaticFiles(directory=BASE/'static'),name='static')

class ChatRequest(BaseModel):
    session_id: str = Field(min_length=3,max_length=80)
    message: str = Field(min_length=1,max_length=1500)
    customer_id: str = Field(default='C00001',min_length=3,max_length=20)

def db(): return connect()

@app.get('/')
def home(): return FileResponse(BASE/'static'/'index.html')

@app.get('/api/health')
def health(): return {'status':'ok','app':'Sahulat AI','langgraph_enabled':LANGGRAPH_AVAILABLE,'llm_enabled':is_llm_enabled()}

@app.get('/api/overview')
def overview(session_id: str='demo-session'):
    con=db(); ensure_session(con,session_id)
    total=con.execute('SELECT COUNT(*) FROM bookings').fetchone()[0]
    active=con.execute("SELECT COUNT(*) FROM bookings WHERE status IN ('Confirmed','Pending','In Progress')").fetchone()[0]
    providers=con.execute('SELECT COUNT(*) FROM providers').fetchone()[0]
    services=con.execute('SELECT COUNT(*) FROM services').fetchone()[0]
    slots=con.execute("SELECT COUNT(*) FROM availability a WHERE date>=? AND NOT EXISTS (SELECT 1 FROM slot_reservations r WHERE r.provider_id=a.provider_id AND r.date=a.date AND r.slot=a.slot)",(date.today().isoformat(),)).fetchone()[0]
    row=con.execute('SELECT customer_id,spent_pkr FROM sessions WHERE session_id=?',(session_id,)).fetchone()
    customer=con.execute('SELECT area,preferred_language FROM customers WHERE customer_id=?',(row['customer_id'],)).fetchone()
    con.close()
    return {'total_bookings':total,'active_bookings':active,'providers':providers,'services':services,'available_slots':slots,'customer_id':row['customer_id'],'area':customer['area'] if customer else 'Karachi','language':customer['preferred_language'] if customer else 'English','session_spend_pkr':row['spent_pkr']}

@app.post('/api/chat')
def chat(req:ChatRequest):
    con=db()
    try:
        ensure_session(con,req.session_id,req.customer_id)
        route=route_message(req.message)
        result=Concierge(con).handle(req.session_id,req.message,req.customer_id,route=route)
        latest=con.execute('SELECT step FROM traces WHERE session_id=? ORDER BY id DESC LIMIT 1',(req.session_id,)).fetchone()
        result['agent']=latest['step'] if latest else route.get('specialist','Sahulat Orchestrator')
        return result
    except Exception as e:
        # Technical detail is kept out of the user-facing response and logs.
        from .db import trace
        trace(con,req.session_id,'System','error','A request failed; exception details withheld from user-facing logs')
        raise HTTPException(status_code=500,detail='The request could not be completed. Please try again.') from e
    finally: con.close()

@app.get('/api/bookings')
def bookings(session_id: str='demo-session'):
    con=db(); s=ensure_session(con,session_id)
    rows=con.execute('''SELECT b.booking_id,b.service_id,s.service_name,b.area,b.scheduled_for,b.slot,b.status,b.quoted_price_pkr,p.provider_name
    FROM bookings b LEFT JOIN services s ON s.service_id=b.service_id LEFT JOIN providers p ON p.provider_id=b.provider_id
    WHERE b.customer_id=? ORDER BY b.created_at DESC LIMIT 30''',(s['customer_id'],)).fetchall()
    con.close(); return [dict(r) for r in rows]

@app.get('/api/providers')
def providers(service: str|None=None, area: str|None=None):
    con=db(); sql='''SELECT p.provider_id,p.provider_name,p.category,p.areas_served,p.rating_avg,p.verified,s.service_name,s.min_price_pkr,s.max_price_pkr,
    COALESCE(rv.review_count,0) AS review_count,COALESCE(rv.review_avg,0) AS review_avg
    FROM providers p JOIN services s ON s.service_id=p.service_id
    LEFT JOIN (SELECT b.provider_id,COUNT(r.review_id) AS review_count,AVG(r.rating) AS review_avg
               FROM bookings b JOIN reviews r ON r.booking_id=b.booking_id GROUP BY b.provider_id) rv
    ON rv.provider_id=p.provider_id WHERE 1=1'''; args=[]
    if service: sql+=' AND (lower(s.service_name) LIKE ? OR lower(p.provider_name) LIKE ?)'; args.extend(['%'+service.lower()+'%','%'+service.lower()+'%'])
    if area: sql+=' AND p.areas_served LIKE ?'; args.append('%'+area+'%')
    sql+=' ORDER BY p.verified DESC,p.rating_avg DESC LIMIT 40'
    rows=con.execute(sql,args).fetchall(); con.close(); return [dict(r) for r in rows]

@app.get('/api/availability')
def availability(service: str, area: str, day: str):
    """Return only real, unreserved slots from the supplied synthetic availability data."""
    con=db()
    try:
        row=con.execute('SELECT service_id,service_name FROM services WHERE lower(service_name)=lower(?)',(service,)).fetchone()
        if not row:
            row=con.execute('SELECT service_id,service_name FROM services WHERE lower(service_name) LIKE ? ORDER BY length(service_name) LIMIT 1',('%'+service.lower()+'%',)).fetchone()
        if not row: return {'service':service,'area':area,'date':day,'slots':[]}
        rows=con.execute("""SELECT a.slot,COUNT(DISTINCT p.provider_id) AS provider_count
            FROM providers p JOIN availability a ON a.provider_id=p.provider_id
            WHERE p.service_id=? AND a.date=? AND (p.areas_served LIKE ? OR p.areas_served LIKE ?)
            AND NOT EXISTS (SELECT 1 FROM slot_reservations r WHERE r.provider_id=p.provider_id AND r.date=a.date AND r.slot=a.slot)
            GROUP BY a.slot ORDER BY a.slot""",(row['service_id'],day,'%'+area+'%','%'+area.lower()+'%')).fetchall()
        return {'service':row['service_name'],'area':area,'date':day,'slots':[dict(x) for x in rows]}
    finally: con.close()

@app.get('/api/messages')
def messages(session_id: str='demo-session'):
    con=db()
    try:
        rows=con.execute('SELECT role,content,created_at FROM messages WHERE session_id=? ORDER BY id DESC LIMIT 60',(session_id,)).fetchall()
        return [dict(r) for r in reversed(rows)]
    finally: con.close()

@app.get('/api/traces')
def traces(session_id: str='demo-session'):
    con=db(); rows=con.execute('SELECT step,event_type,detail,created_at FROM traces WHERE session_id=? ORDER BY id DESC LIMIT 40',(session_id,)).fetchall(); con.close(); return [dict(r) for r in rows]

@app.get('/api/wallet')
def wallet(session_id: str='demo-session'):
    con=db(); s=ensure_session(con,session_id)
    rows=con.execute('SELECT payment_id,booking_id,amount_pkr,method,status,created_at FROM payments WHERE session_id=? ORDER BY created_at DESC LIMIT 20',(session_id,)).fetchall()
    data={'spent_pkr':s['spent_pkr'],'limit_pkr':10000,'transactions':[dict(r) for r in rows]}; con.close(); return data

@app.get('/api/evaluation')
def evaluation():
    path=BASE.parent/'docs'/'evaluation_report.json'
    if path.exists():
        import json
        return json.loads(path.read_text(encoding='utf-8'))
    return {'status':'not_run','message':'Run python scripts/run_eval.py to generate the 10-scenario evaluation report.'}
