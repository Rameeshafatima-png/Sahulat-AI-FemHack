from __future__ import annotations
import csv, json, sqlite3
from pathlib import Path
from datetime import datetime
import os

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data' / 'clean'
DB_PATH = Path(
    os.environ.get(
        "SAHULAT_DB_PATH",
        "/tmp/sahulat.db" if os.environ.get("VERCEL") else str(ROOT / "sahulat.db")
    )
)

SCHEMA = '''
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS customers(customer_id TEXT PRIMARY KEY, full_name TEXT, area TEXT, city TEXT, preferred_language TEXT);
CREATE TABLE IF NOT EXISTS services(service_id TEXT PRIMARY KEY, category TEXT, service_name TEXT, min_price_pkr INTEGER, max_price_pkr INTEGER);
CREATE TABLE IF NOT EXISTS providers(provider_id TEXT PRIMARY KEY, provider_name TEXT, service_id TEXT, category TEXT, areas_served TEXT, rating_avg REAL, years_experience INTEGER, verified INTEGER);
CREATE TABLE IF NOT EXISTS availability(provider_id TEXT, date TEXT, slot TEXT, PRIMARY KEY(provider_id,date,slot));
CREATE TABLE IF NOT EXISTS bookings(booking_id TEXT PRIMARY KEY, customer_id TEXT, provider_id TEXT, service_id TEXT, area TEXT, scheduled_for TEXT, slot TEXT, status TEXT, quoted_price_pkr INTEGER, created_at TEXT);
CREATE TABLE IF NOT EXISTS payments(payment_id TEXT PRIMARY KEY, booking_id TEXT, session_id TEXT, amount_pkr INTEGER, method TEXT, status TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS sessions(session_id TEXT PRIMARY KEY, customer_id TEXT, state_json TEXT NOT NULL DEFAULT '{}', spent_pkr INTEGER NOT NULL DEFAULT 0, created_at TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT, role TEXT, content TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS traces(id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT, step TEXT, event_type TEXT, detail TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS slot_reservations(provider_id TEXT NOT NULL, date TEXT NOT NULL, slot TEXT NOT NULL, booking_id TEXT NOT NULL UNIQUE, PRIMARY KEY(provider_id,date,slot));
CREATE TABLE IF NOT EXISTS reviews(review_id TEXT PRIMARY KEY, booking_id TEXT, rating INTEGER, comment TEXT, reviewed_at TEXT);
'''

def connect(path: str | Path | None = None):
    db_path = Path(path) if path else DB_PATH
    db_path.parent.mkdir(parents=True, exist_ok=True)

    con = sqlite3.connect(
        str(db_path),
        check_same_thread=False,
        timeout=30
    )
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    con.executescript(SCHEMA)

    return con

def _rows(filename):
    with open(DATA/filename, newline='', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

def seed(con):
    cur=con.cursor()
    if cur.execute('SELECT COUNT(*) FROM services').fetchone()[0] == 0:
        cur.executemany('INSERT INTO services VALUES(?,?,?,?,?)',[(r['service_id'],r['category'],r['service_name'],int(float(r['min_price_pkr'])),int(float(r['max_price_pkr']))) for r in _rows('services.csv')])
    if cur.execute('SELECT COUNT(*) FROM customers').fetchone()[0] == 0:
        cur.executemany('INSERT INTO customers VALUES(?,?,?,?,?)',[(r['customer_id'],r['full_name'],r['area'],r['city'],r['preferred_language']) for r in _rows('customers.csv')])
    if cur.execute('SELECT COUNT(*) FROM providers').fetchone()[0] == 0:
        cur.executemany('INSERT INTO providers VALUES(?,?,?,?,?,?,?,?)',[(r['provider_id'],r['provider_name'],r['service_id'],r['category'],r['areas_served'],float(r['rating_avg']),int(r['years_experience']),1 if str(r['verified']).lower()=='true' else 0) for r in _rows('providers.csv')])
    if cur.execute('SELECT COUNT(*) FROM availability').fetchone()[0] == 0:
        cur.executemany('INSERT OR IGNORE INTO availability VALUES(?,?,?)',[(r['provider_id'],r['date'],r['slot']) for r in _rows('provider_availability.csv')])
    if cur.execute('SELECT COUNT(*) FROM bookings').fetchone()[0] == 0:
        historical=[]
        for r in _rows('bookings.csv'):
            scheduled=str(r.get('scheduled_for',''))
            historical.append((r['booking_id'],r['customer_id'],r['provider_id'],r['service_id'],r['area'],scheduled,'',r['status'],int(float(r['quoted_price_pkr'] or 0)),r.get('booked_at') or datetime.now().isoformat()))
        cur.executemany('INSERT OR IGNORE INTO bookings VALUES(?,?,?,?,?,?,?,?,?,?)',historical)
    if cur.execute('SELECT COUNT(*) FROM payments').fetchone()[0] == 0:
        historical_payments=[]
        for r in _rows('payments.csv'):
            historical_payments.append((r['payment_id'],r['booking_id'],None,int(float(r['amount_pkr'] or 0)),r['method'],'Historical dataset record',r.get('paid_at') or datetime.now().isoformat()))
        cur.executemany('INSERT OR IGNORE INTO payments VALUES(?,?,?,?,?,?,?)',historical_payments)
    if cur.execute('SELECT COUNT(*) FROM reviews').fetchone()[0] == 0:
        cur.executemany('INSERT OR IGNORE INTO reviews VALUES(?,?,?,?,?)',[(r['review_id'],r['booking_id'],int(float(r['rating'] or 0)),r.get('comment',''),r.get('reviewed_at','')) for r in _rows('reviews.csv')])
    con.commit()

def ensure_session(con, session_id: str, customer_id: str='C00001'):
    row=con.execute('SELECT * FROM sessions WHERE session_id=?',(session_id,)).fetchone()
    if not row:
        exists=con.execute('SELECT customer_id FROM customers WHERE customer_id=?',(customer_id,)).fetchone()
        if not exists: customer_id='C00001'
        now=datetime.now().isoformat(timespec='seconds')
        con.execute('INSERT INTO sessions(session_id,customer_id,state_json,spent_pkr,created_at,updated_at) VALUES(?,?,?,0,?,?)',(session_id,customer_id,'{}',now,now)); con.commit()
        row=con.execute('SELECT * FROM sessions WHERE session_id=?',(session_id,)).fetchone()
    return row

def trace(con, session_id, step, event_type, detail):
    # Never pass customer names, phone numbers, emails, addresses or free-form message text here.
    con.execute('INSERT INTO traces(session_id,step,event_type,detail,created_at) VALUES(?,?,?,?,?)',(session_id,step,event_type,detail[:500],datetime.now().isoformat(timespec='seconds')))
    con.commit()
