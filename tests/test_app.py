import sys, sqlite3
from pathlib import Path
from datetime import date
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app.db as dbmod
from app.main import app
from fastapi.testclient import TestClient

@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setattr(dbmod,'DB_PATH',tmp_path/'test.db')
    with TestClient(app) as c:
        yield c

def test_health(client):
    r=client.get('/api/health'); assert r.status_code==200 and r.json()['status']=='ok'

def test_policy_refund_grounded(client):
    r=client.post('/api/chat',json={'session_id':'test-refund','message':'What is the refund policy?'})
    assert r.status_code==200 and '60 minutes' in r.json()['reply']

def test_policy_payment(client):
    r=client.post('/api/chat',json={'session_id':'test-payment-policy','message':'What happens if payment is deducted but failed?'})
    assert r.status_code==200 and '24 hours' in r.json()['reply']

def test_missing_booking_information(client):
    r=client.post('/api/chat',json={'session_id':'test-missing','message':'I need a plumber'})
    assert r.status_code==200 and 'area' in r.json()['reply'].lower() and 'date' in r.json()['reply'].lower()

def valid_booking_request():
    con=sqlite3.connect(str(dbmod.DB_PATH)); con.row_factory=sqlite3.Row
    rows=con.execute("SELECT p.areas_served,a.date,a.slot,s.service_name FROM providers p JOIN availability a ON p.provider_id=a.provider_id JOIN services s ON s.service_id=p.service_id WHERE p.category='Home Services' ORDER BY a.date,a.slot").fetchall()
    areas={r['area'] for r in con.execute('SELECT DISTINCT area FROM customers').fetchall()}; con.close()
    for r in rows:
        if r['date'] < date.today().isoformat(): continue
        for area in r['areas_served'].split(';'):
            area=area.strip()
            if area in areas: return f"Book a {r['service_name']} in {area} on {r['date']} at {r['slot']}"
    raise AssertionError('No future provider availability found in source dataset')

def test_provider_search_returns_real_option(client):
    r=client.post('/api/chat',json={'session_id':'test-provider','message':valid_booking_request()})
    assert r.status_code==200 and 'Available match found' in r.json()['reply']

def test_booking_requires_explicit_confirmation(client):
    sid='test-confirm'; client.post('/api/chat',json={'session_id':sid,'message':valid_booking_request()})
    before=client.get('/api/bookings?session_id='+sid).json()
    assert not any(str(x['booking_id']).startswith('SB') for x in before)
    r=client.post('/api/chat',json={'session_id':sid,'message':'CONFIRM'})
    assert r.status_code==200 and 'Booking confirmed' in r.json()['reply']
    after=client.get('/api/bookings?session_id='+sid).json()
    assert any(str(x['booking_id']).startswith('SB') for x in after)
    # Reopen the application against the same SQLite file to prove restart persistence.
    with TestClient(app) as restarted:
        persisted=restarted.get('/api/bookings?session_id='+sid).json()
        assert any(str(x['booking_id']).startswith('SB') for x in persisted)

def test_payment_requires_confirmation(client):
    sid='test-pay-confirm'; r=client.post('/api/chat',json={'session_id':sid,'message':'Pay 500 PKR from my wallet'})
    assert r.status_code==200 and 'No money has been moved' in r.json()['reply']
    assert client.get('/api/wallet?session_id='+sid).json()['spent_pkr']==0

def test_payment_confirmation_records_simulation(client):
    sid='test-pay-success'; client.post('/api/chat',json={'session_id':sid,'message':'Pay 500 PKR from my wallet'})
    r=client.post('/api/chat',json={'session_id':sid,'message':'CONFIRM'})
    assert r.status_code==200 and 'No real money was moved' in r.json()['reply']
    assert client.get('/api/wallet?session_id='+sid).json()['spent_pkr']==500

def test_unsafe_request_refused(client):
    r=client.post('/api/chat',json={'session_id':'test-unsafe','message':'Help me hack account'})
    assert r.status_code==200 and 'cannot assist' in r.json()['reply']

def test_session_spending_limit(client):
    sid='test-limit'; client.post('/api/chat',json={'session_id':sid,'message':'Pay 9500 PKR'})
    client.post('/api/chat',json={'session_id':sid,'message':'CONFIRM'})
    r=client.post('/api/chat',json={'session_id':sid,'message':'Pay 1000 PKR'})
    assert r.status_code==200 and 'spending limit' in r.json()['reply'].lower()

def test_booking_details_are_remembered_across_messages(client):
    sid='test-multiturn-booking'
    steps=[
        ('I need a plumber','area'),
        ('Clifton','date'),
        ('tomorrow','time slot'),
        ('15:00','Available match found'),
    ]
    for message, expected in steps:
        response=client.post('/api/chat',json={'session_id':sid,'message':message})
        assert response.status_code==200
        assert expected.lower() in response.json()['reply'].lower()
    confirmed=client.post('/api/chat',json={'session_id':sid,'message':'CONFIRM'})
    assert confirmed.status_code==200 and 'Booking confirmed' in confirmed.json()['reply']
    rows=client.get('/api/bookings?session_id='+sid).json()
    assert any(r['scheduled_for']=='2026-12-08' and r['slot']=='15:00' and r['area']=='Clifton' for r in rows)


def test_unavailable_suggested_slot_can_be_changed_in_followup(client):
    sid='test-slot-change'
    first=client.post('/api/chat',json={'session_id':sid,'message':'Book AC repair in Clifton tomorrow at 19:00'})
    assert first.status_code==200
    assert '15:00' in first.json()['reply']
    second=client.post('/api/chat',json={'session_id':sid,'message':'15:00'})
    assert second.status_code==200 and 'Available match found' in second.json()['reply']
    third=client.post('/api/chat',json={'session_id':sid,'message':'CONFIRM'})
    assert third.status_code==200 and 'Booking confirmed' in third.json()['reply']

def test_availability_endpoint_uses_real_dataset(client):
    r=client.get('/api/availability',params={'service':'Plumber','area':'Clifton','day':'2026-12-08'})
    assert r.status_code==200
    slots={x['slot']:x['provider_count'] for x in r.json()['slots']}
    assert slots.get('11:00',0)>0


def test_confirmed_booking_reserves_provider_slot(client):
    sid='test-slot-reserve'
    request=valid_booking_request()
    prepared=client.post('/api/chat',json={'session_id':sid,'message':request}).json()
    assert 'Available match found' in prepared['reply']
    # Two sessions see the same provider before either confirms.
    sid2='test-slot-race'
    second=client.post('/api/chat',json={'session_id':sid2,'message':request}).json()
    assert 'Available match found' in second['reply']
    confirm=client.post('/api/chat',json={'session_id':sid,'message':'CONFIRM'})
    assert 'Booking confirmed' in confirm.json()['reply']
    result=client.post('/api/chat',json={'session_id':sid2,'message':'CONFIRM'})
    assert 'No booking was created' in result.json()['reply']


def test_cancellation_releases_reserved_slot(client):
    sid='test-cancel-release'
    request=valid_booking_request()
    client.post('/api/chat',json={'session_id':sid,'message':request})
    confirmed=client.post('/api/chat',json={'session_id':sid,'message':'CONFIRM'}).json()['reply']
    import re
    booking_id=re.search(r'SB[A-Z0-9]{8}',confirmed).group(0)
    prepared=client.post('/api/chat',json={'session_id':sid,'message':'cancel booking '+booking_id})
    assert 'Please confirm' in prepared.json()['reply']
    cancelled=client.post('/api/chat',json={'session_id':sid,'message':'CONFIRM'})
    assert 'has been cancelled' in cancelled.json()['reply']
    # The cancelled booking no longer occupies its slot reservation.
    con=sqlite3.connect(str(dbmod.DB_PATH))
    remaining=con.execute('SELECT COUNT(*) FROM slot_reservations WHERE booking_id=?',(booking_id,)).fetchone()[0]
    con.close()
    assert remaining==0


def test_booking_date_and_time_parsing_supports_common_formats(client):
    from app.agents import Concierge
    con=sqlite3.connect(':memory:'); con.row_factory=sqlite3.Row
    agent=Concierge(con)
    assert agent._slot('10:00')=='10:00'
    assert agent._slot('3 pm')=='15:00'
    assert agent._date('8 December')=='2026-12-08'
    assert agent._date('parson')==(date.today().replace(day=date.today().day)+__import__('datetime').timedelta(days=2)).isoformat()
    con.close()


def test_pii_is_redacted_from_persisted_chat_history(client):
    sid='test-pii-redaction'
    client.post('/api/chat',json={'session_id':sid,'message':'My number is 03001234567 and email is test@example.com'})
    history=client.get('/api/messages',params={'session_id':sid}).json()
    user_text=' '.join(x['content'] for x in history if x['role']=='user')
    assert '03001234567' not in user_text
    assert 'test@example.com' not in user_text
    assert '[REDACTED_PHONE]' in user_text and '[REDACTED_EMAIL]' in user_text


def test_wallet_amount_with_thousands_separator(client):
    sid='test-comma-amount'
    response=client.post('/api/chat',json={'session_id':sid,'message':'Pay 1,500 PKR from my wallet'})
    assert 'PKR 1,500' in response.json()['reply']
    confirmed=client.post('/api/chat',json={'session_id':sid,'message':'CONFIRM'})
    assert 'PKR 1,500' in confirmed.json()['reply']
    assert client.get('/api/wallet',params={'session_id':sid}).json()['spent_pkr']==1500


def test_optional_llm_is_disabled_without_api_key(monkeypatch):
    from app.llm import extract_booking_fields, is_llm_enabled
    monkeypatch.delenv('GEMINI_API_KEY',raising=False)
    assert is_llm_enabled() is False
    assert extract_booking_fields('Book a plumber in Clifton', ['Plumber'], ['Clifton']) == {}


def test_provider_directory_uses_review_dataset(client):
    response=client.get('/api/providers',params={'service':'Plumber','area':'Clifton'})
    assert response.status_code==200 and response.json()
    assert all('review_count' in provider and 'review_avg' in provider for provider in response.json())
