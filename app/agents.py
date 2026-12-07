from __future__ import annotations
import json, re, uuid
from datetime import date, datetime, timedelta
from pathlib import Path
from .db import trace
from .specialists import HomeServicesAgent, HealthAppointmentsAgent, PolicySupportAgent, WalletSafetyAgent
from .llm import extract_booking_fields

SESSION_LIMIT_PKR = 10000
POLICY_PATH = Path(__file__).resolve().parent / 'data' / 'clean' / 'sahulat_policies_faq.md'

UNSAFE_TERMS = ('hack account','steal','weapon','explosive','drug dealer','bypass payment','fake receipt','someone else password')
AREA_ALIASES = {'fb area':'FB Area','f.b. area':'FB Area','gulshan':'Gulshan-e-Iqbal','gulshan iqbal':'Gulshan-e-Iqbal','gulshan-e-iqbal':'Gulshan-e-Iqbal','johar':'Gulistan-e-Johar','gulistan e johar':'Gulistan-e-Johar','north nazimabad':'North Nazimabad','dha phase 5':'DHA','dha phase 6':'DHA','defence':'DHA'}
SYNONYMS = {
 'AC Repair':['ac repair','air conditioner','ac service'], 'Electrician':['electrician','electric repair','wiring'],
 'Plumber':['plumber','plumbing','pipe leak','tap repair'], 'Deep Cleaning':['deep cleaning','cleaning','house cleaning'],
 'Carpenter':['carpenter','carpentry','furniture repair'], 'Pest Control':['pest control','termite','cockroach'],
 'GP Consultation':['doctor','gp','general physician','doctor appointment','clinic'],
 'Lab Test at Home':['lab test','blood test','test at home'], 'Physiotherapy Session':['physio','physiotherapy'],
 'Dental Check-up':['dentist','dental','tooth'], 'Home Tutor (Math)':['math tutor','maths tutor','math teacher','home tutor','tutor'],
 'Quran Tutor':['quran tutor','quran teacher'], 'Coding Class':['coding class','programming tutor']
}

class Concierge:
    def __init__(self, con):
        self.con=con
        self.home_agent=HomeServicesAgent(con)
        self.health_agent=HealthAppointmentsAgent(con)
        self.policy_agent=PolicySupportAgent(con)
        self.wallet_agent=WalletSafetyAgent(con, SESSION_LIMIT_PKR)

    def _state(self, session):
        try: return json.loads(session['state_json'] or '{}')
        except Exception: return {}

    def _save_state(self, sid, state):
        self.con.execute('UPDATE sessions SET state_json=?,updated_at=CURRENT_TIMESTAMP WHERE session_id=?',(json.dumps(state),sid)); self.con.commit()

    def _policy(self, msg):
        return self.policy_agent.retrieve_grounded_policy(msg)

    def _service(self,msg):
        q=msg.lower()
        for service, words in SYNONYMS.items():
            if any(w in q for w in words):
                return self.con.execute('SELECT * FROM services WHERE service_name=?',(service,)).fetchone()
        return None

    def _area(self,msg):
        q=msg.lower()
        areas=[r['area'] for r in self.con.execute('SELECT DISTINCT area FROM customers').fetchall()]
        for a in sorted(areas,key=len,reverse=True):
            if a.lower() in q: return a
        for k,v in AREA_ALIASES.items():
            if k in q: return v
        return None

    def _date(self,msg):
        q=msg.lower().strip()
        iso=re.search(r'\b(2026-\d{2}-\d{2})\b',q)
        if iso: return iso.group(1)
        today=date.today()
        if any(x in q for x in ['day after tomorrow','parson','parso']):
            return (today+timedelta(days=2)).isoformat()
        if any(x in q for x in ['tomorrow','kal']):
            return (today+timedelta(days=1)).isoformat()
        if any(x in q for x in ['today','aaj']):
            return today.isoformat()
        # Accept natural dates such as "8 Dec" or "8 December" in the dataset year.
        months={'jan':1,'january':1,'feb':2,'february':2,'mar':3,'march':3,'apr':4,'april':4,'may':5,'jun':6,'june':6,'jul':7,'july':7,'aug':8,'august':8,'sep':9,'september':9,'oct':10,'october':10,'nov':11,'november':11,'dec':12,'december':12}
        m=re.search(r'\b(\d{1,2})(?:st|nd|rd|th)?\s+(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b',q)
        if m:
            month=months[m.group(2)]
            try: return date(2026,month,int(m.group(1))).isoformat()
            except ValueError: return None
        return None

    def _slot(self,msg):
        q=msg.lower().strip()
        m=re.search(r'\b([01]?\d|2[0-3]):([0-5]\d)\b',q)
        if m: return f'{int(m.group(1)):02d}:{m.group(2)}'
        m=re.search(r'\b(1[0-2]|0?[1-9])\s*(am|pm)\b',q)
        if m:
            h=int(m.group(1)); suffix=m.group(2)
            if suffix=='pm' and h<12: h+=12
            if suffix=='am' and h==12: h=0
            return f'{h:02d}:00'
        m=re.search(r'\b(9|10|11|12|13|15|17|19)\s*(?:baje)?\b',q)
        if m: return f'{int(m.group(1)):02d}:00'
        return None

    def _provider_options(self, service_id, area, day, slot=None):
        service=self.con.execute('SELECT category FROM services WHERE service_id=?',(service_id,)).fetchone()
        agent=self.health_agent if service and service['category']=='Health' else self.home_agent
        return agent.search_available_providers(service_id,area,day,slot)

    def handle(self, session_id, message, customer_id='C00001', route=None):
        msg=(message or '').strip()
        session=self.con.execute('SELECT * FROM sessions WHERE session_id=?',(session_id,)).fetchone()
        if not session:
            from .db import ensure_session
            session=ensure_session(self.con,session_id,customer_id)
        state=self._state(session)
        safe_msg=re.sub(r'(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b','[REDACTED_EMAIL]',msg)
        safe_msg=re.sub(r'(?<!\d)(?:\+92|0)?3\d{9}(?!\d)','[REDACTED_PHONE]',safe_msg)
        safe_msg=re.sub(r'\b\d{5}-\d{7}-\d\b','[REDACTED_ID]',safe_msg)
        self.con.execute('INSERT INTO messages(session_id,role,content,created_at) VALUES(?,?,?,?)',(session_id,'user',safe_msg,datetime.now().isoformat(timespec='seconds'))); self.con.commit()
        specialist=(route or {}).get('specialist','Sahulat Orchestrator')
        # Session state wins over a one-message classifier for follow-up turns.
        draft_for_route=state.get('booking_draft') or {}
        if draft_for_route.get('service_id'):
            routed_service=self.con.execute('SELECT category FROM services WHERE service_id=?',(draft_for_route['service_id'],)).fetchone()
            specialist='Health Appointments Agent' if routed_service and routed_service['category']=='Health' else 'Home Services Agent'
        pending_for_route=state.get('pending_action',{})
        if pending_for_route.get('type')=='payment':
            specialist='Wallet Safety Agent'
        elif pending_for_route.get('type')=='booking':
            specialist='Health Appointments Agent' if pending_for_route.get('category')=='Health' else 'Home Services Agent'
        elif pending_for_route.get('type')=='cancel':
            specialist='Home Services Agent'
        trace(self.con,session_id,'Orchestrator','agent_step','Request classified; sensitive text excluded from trace')
        trace(self.con,session_id,'Orchestrator','handoff',f'Request routed to {specialist}')

        if any(term in msg.lower() for term in UNSAFE_TERMS):
            answer='I can help with legitimate Sahulat services, bookings, policy questions and safe payment support. I cannot assist with that request.'
            trace(self.con,session_id,'Orchestrator','guardrail','Out-of-scope or unsafe request refused')
            return self._reply(session_id,answer,'guardrail')

        pending=state.get('pending_action')
        if pending and msg.lower() in ['confirm','yes','haan','ji confirm','confirm booking','confirm payment','confirm cancellation']:
            kind=pending.get('type')
            if kind=='booking':
                booking_agent=self.health_agent if pending.get('category')=='Health' else self.home_agent
                outcome=booking_agent.confirm_booking(pending,session['customer_id'])
                if not outcome['ok']:
                    state.pop('pending_action',None); self._save_state(session_id,state)
                    if outcome.get('reason')=='slot_taken':
                        return self._reply(session_id,'Sorry, that slot was just taken by another booking. No booking was created. Please choose another available time.','availability')
                    return self._reply(session_id,'The booking could not be saved safely. No booking was created. Please try again.','error')
                bid=outcome['booking_id']
                state.pop('pending_action',None); state.pop('booking_draft',None); state['last_booking_id']=bid; self._save_state(session_id,state)
                trace(self.con,session_id,booking_agent.name,'tool_call','Booking created and provider slot reserved after explicit confirmation')
                return self._reply(session_id,f"Booking confirmed. Your booking ID is **{bid}**. {pending['service_name']} with {pending['provider_name']} in {pending['area']} on {pending['date']} at {pending['slot']}. Estimated quote: PKR {pending['quote']:,}. The final price must be confirmed by the provider before work starts.",'booking')
            if kind=='payment':
                amount=int(pending['amount'])
                outcome=self.wallet_agent.charge_simulated_wallet(session_id,amount,pending.get('booking_id'))
                if not outcome['ok']:
                    state.pop('pending_action',None); self._save_state(session_id,state)
                    if outcome.get('reason')=='spend_limit':
                        return self._reply(session_id,f'This would exceed the PKR {SESSION_LIMIT_PKR:,} session spending limit. No payment was made.','guardrail')
                    return self._reply(session_id,'The simulated payment could not be recorded. No payment was made. Please try again.','error')
                state.pop('pending_action',None); self._save_state(session_id,state)
                trace(self.con,session_id,'Wallet Safety Agent','tool_call','Simulated wallet charge completed atomically after explicit confirmation')
                return self._reply(session_id,f"Simulated wallet payment successful. Transaction ID: **{outcome['payment_id']}**. Amount: PKR {amount:,}. Session spend: PKR {outcome['spent_pkr']:,} / PKR {SESSION_LIMIT_PKR:,}. No real money was moved.",'payment')
            if kind=='cancel':
                bid=pending['booking_id']
                if not self.home_agent.cancel_booking(bid,session['customer_id']):
                    state.pop('pending_action',None); self._save_state(session_id,state)
                    return self._reply(session_id,'I could not cancel that booking. It may already be cancelled or may not belong to this demo customer.','cancellation')
                state.pop('pending_action',None); self._save_state(session_id,state)
                trace(self.con,session_id,'Home Services Agent','tool_call','Booking cancellation completed and slot released after explicit confirmation')
                return self._reply(session_id,f'Booking **{bid}** has been cancelled in the demo system. Policy: free cancellation is available up to 2 hours before the slot; late home-service cancellations may incur PKR 200.','cancellation')

        if pending and any(x in msg.lower() for x in ['no','not now','cancel request']):
            state.pop('pending_action',None); state.pop('booking_draft',None); self._save_state(session_id,state)
            return self._reply(session_id,'No action was taken. Your pending request has been cleared.','assistant')

        if any(x in msg.lower() for x in ['cancel booking','cancel my booking','cancel appointment']):
            m=re.search(r'\b(SB[A-Z0-9]{8})\b',msg.upper())
            bid=m.group(1) if m else state.get('last_booking_id')
            row=self.con.execute('SELECT booking_id,status FROM bookings WHERE booking_id=? AND customer_id=?',(bid,session['customer_id'])).fetchone() if bid else None
            if not row: return self._reply(session_id,'Please provide the Sahulat booking ID you want to cancel. I could not identify a booking in this session.','home_services')
            if row['status']=='Cancelled': return self._reply(session_id,'That booking is already cancelled.','home_services')
            state['pending_action']={'type':'cancel','booking_id':bid}; self._save_state(session_id,state)
            return self._reply(session_id,f'Please confirm: cancel booking **{bid}**? Reply **CONFIRM** to proceed.','home_services')

        if any(x in msg.lower() for x in ['refund','no show','no-show','money back','policy','policy?','deducted','verified provider','female provider','support hours','late cancellation','reschedule','price range','final quote']):
            trace(self.con,session_id,'Policy & Support Agent','agent_step','Retrieved relevant section from sahulat_policies_faq.md')
            return self._reply(session_id,self._policy(msg),'policy')

        if any(x in msg.lower() for x in ['pay','wallet','charge my','make payment']) and re.search(r'\b\d{2,6}\b',msg):
            amount_match=re.search(r'(?<!\d)(\d{1,3}(?:,\d{3})+|\d{2,6})(?!\d)',msg)
            amount=int(amount_match.group(1).replace(',','')) if amount_match else 0
            if amount<=0 or amount>SESSION_LIMIT_PKR: return self._reply(session_id,f'Payment amount must be between PKR 1 and PKR {SESSION_LIMIT_PKR:,} per request.','guardrail')
            if int(session['spent_pkr'])+amount>SESSION_LIMIT_PKR: return self._reply(session_id,f'This exceeds the PKR {SESSION_LIMIT_PKR:,} session spending limit. No payment was attempted.','guardrail')
            bm=re.search(r'\b(SB[A-Z0-9]{8})\b',msg.upper())
            state['pending_action']={'type':'payment','amount':amount,'booking_id':bm.group(1) if bm else None}; self._save_state(session_id,state)
            trace(self.con,session_id,'Wallet Safety Agent','guardrail','Payment prepared; awaiting explicit user confirmation')
            return self._reply(session_id,f'You are requesting a simulated Sahulat Wallet payment of **PKR {amount:,}**. No money has been moved. Reply **CONFIRM** to authorise this demo transaction. Session limit: PKR {SESSION_LIMIT_PKR:,}.','payment')

        # Continue an unfinished booking across messages. This draft is stored in
        # SQLite session memory, so users can provide area, date and time separately.
        service=self._service(msg)
        draft=state.get('booking_draft', {})
        llm_fields={}
        booking_language=('book','need','want','looking','chahiye','mujhe','appointment','service','repair','tutor','doctor','leak','broken','fix','plumb','electric','clean','ac ')
        if not service and not draft and any(term in msg.lower() for term in booking_language):
            service_names=[r['service_name'] for r in self.con.execute('SELECT service_name FROM services').fetchall()]
            areas=[r['area'] for r in self.con.execute('SELECT DISTINCT area FROM customers').fetchall()]
            llm_fields=extract_booking_fields(msg,service_names,areas)
            if llm_fields.get('service_name'):
                service=self.con.execute('SELECT * FROM services WHERE service_name=?',(llm_fields['service_name'],)).fetchone()
        if service or draft:
            if service is None and draft.get('service_id'):
                service=self.con.execute('SELECT * FROM services WHERE service_id=?',(draft['service_id'],)).fetchone()
            if service is None:
                state.pop('booking_draft',None); self._save_state(session_id,state)
                return self._reply(session_id,'I lost the service details for that booking request. Please tell me which service you want to book.','booking')

            category=service['category']; agent='Health Appointments Agent' if category=='Health' else 'Home Services Agent'
            trace(self.con,session_id,agent,'agent_step','Specialist agent selected; booking details collected from session context')
            preferences=state.setdefault('preferences',{})
            detected_area=self._area(msg) or llm_fields.get('area')
            if detected_area: preferences['area']=detected_area
            area=detected_area or draft.get('area') or preferences.get('area')
            day=self._date(msg) or llm_fields.get('date') or draft.get('date')
            slot=self._slot(msg) or llm_fields.get('slot') or draft.get('slot')
            draft={'service_id':service['service_id'],'area':area,'date':day,'slot':slot}
            state['booking_draft']=draft
            missing=[]
            if not area: missing.append('your Karachi area (for example Clifton or DHA)')
            if not day: missing.append('date (YYYY-MM-DD, today or tomorrow)')
            if not slot: missing.append('time slot (09:00, 11:00, 13:00, 15:00, 17:00 or 19:00)')
            if missing:
                self._save_state(session_id,state)
                return self._reply(session_id,'I can help arrange **'+service['service_name']+'**. Please share '+', '.join(missing)+'. You can send these details in separate messages; I will keep your booking request in this session.','booking')

            today=date.today().isoformat()
            if day<today:
                self._save_state(session_id,state)
                return self._reply(session_id,'That date is in the past. Please choose today or a future date.','booking')
            if day>'2026-12-12':
                self._save_state(session_id,state)
                return self._reply(session_id,'The supplied dataset has provider availability only through **12 December 2026**. Please choose a date between today and 2026-12-12.','booking')
            options=self._provider_options(service['service_id'],area,day,slot)
            trace(self.con,session_id,agent,'tool_call','Provider and availability lookup executed against supplied CSV data')
            if not options:
                available=self._provider_options(service['service_id'],area,day)
                if available:
                    slots=sorted({r['slot'] for r in available})
                    self._save_state(session_id,state)
                    return self._reply(session_id,f'No matching provider is available in {area} at {slot} on {day}. Available slots for this service and area: **{", ".join(slots)}**. Please reply with one of these times and I will continue your booking.','availability')
                self._save_state(session_id,state)
                return self._reply(session_id,f'I could not find an available {service["service_name"]} provider for {area} on {day} in the supplied availability data. Your request is saved. Try another date or area.','availability')
            p=options[0]; quote=int((int(p['min_price_pkr'])+int(p['max_price_pkr']))/2)
            state.pop('booking_draft',None)
            state['pending_action']={'type':'booking','provider_id':p['provider_id'],'provider_name':p['provider_name'],'service_id':service['service_id'],'service_name':service['service_name'],'category':category,'area':area,'date':day,'slot':slot,'quote':quote}
            self._save_state(session_id,state)
            return self._reply(session_id,f'Available match found from the supplied provider and availability data:\n\n- **{p["provider_name"]}** ({"Verified" if p["verified"] else "Not marked verified"})\n- Rating: {float(p["rating_avg"]):.1f}/5\n- Service: {service["service_name"]}\n- Area: {area}\n- Slot: {day} at {slot}\n- Dataset price range: PKR {int(p["min_price_pkr"]):,}–{int(p["max_price_pkr"]):,}\n\nEstimated midpoint: PKR {quote:,}. This is not a final quote. Reply **CONFIRM** to create the booking, or **NO** to discard it.','booking')

        if any(x in msg.lower() for x in ['hello','hi','salam','assalam','help','what can you do']):
            return self._reply(session_id,'Assalam-o-Alaikum! I am Sahulat AI. I can help you find and book home services or health appointments, explain Sahulat policies, check booking status, request cancellations and prepare simulated wallet payments. I will always ask for confirmation before creating a booking, cancelling it or charging the demo wallet.','assistant')
        return self._reply(session_id,'I can help with home services, health appointments, Sahulat policies, booking cancellations and simulated wallet payments. Try: “Book a plumber in Clifton tomorrow at 11:00” or ask “What is the refund policy?”','assistant')

    def _reply(self,sid,text,intent):
        self.con.execute('INSERT INTO messages(session_id,role,content,created_at) VALUES(?,?,?,?)',(sid,'assistant',text,datetime.now().isoformat(timespec='seconds'))); self.con.commit()
        return {'reply':text,'intent':intent}
