"""Specialist agents and their narrowly scoped tools for the Sahulat concierge.

These are deterministic, tool-using agents backed by the supplied synthetic data.
They do not pretend to be autonomous LLMs; each agent owns a bounded responsibility.
"""
from __future__ import annotations

import uuid
from pathlib import Path
from datetime import datetime

POLICY_PATH = Path(__file__).resolve().parent / 'data' / 'clean' / 'sahulat_policies_faq.md'


class HomeServicesAgent:
    name = 'Home Services Agent'

    def __init__(self, connection):
        self.con = connection

    def search_available_providers(self, service_id: str, area: str, day: str, slot: str | None = None):
        sql = '''SELECT p.provider_id,p.provider_name,p.rating_avg,p.verified,p.years_experience,
                        a.date,a.slot,s.service_name,s.min_price_pkr,s.max_price_pkr
                 FROM providers p
                 JOIN availability a ON a.provider_id=p.provider_id
                 JOIN services s ON s.service_id=p.service_id
                 WHERE p.service_id=? AND a.date=?
                   AND (p.areas_served LIKE ? OR p.areas_served LIKE ?)
                   AND NOT EXISTS (
                       SELECT 1 FROM slot_reservations r
                       WHERE r.provider_id=p.provider_id AND r.date=a.date AND r.slot=a.slot
                   )'''
        args: list[object] = [service_id, day, f'%{area}%', f'%{area.lower()}%']
        if slot:
            sql += ' AND a.slot=?'
            args.append(slot)
        sql += ' ORDER BY p.verified DESC,p.rating_avg DESC LIMIT 12'
        return self.con.execute(sql, args).fetchall()

    def confirm_booking(self, pending: dict, customer_id: str) -> dict:
        booking_id = 'SB' + uuid.uuid4().hex[:8].upper()
        now = datetime.now().isoformat(timespec='seconds')
        try:
            self.con.execute('BEGIN IMMEDIATE')
            available = self.con.execute('''SELECT 1 FROM availability a
                WHERE a.provider_id=? AND a.date=? AND a.slot=?
                AND NOT EXISTS (SELECT 1 FROM slot_reservations r
                    WHERE r.provider_id=a.provider_id AND r.date=a.date AND r.slot=a.slot)''',
                (pending['provider_id'], pending['date'], pending['slot'])).fetchone()
            if not available:
                self.con.rollback()
                return {'ok': False, 'reason': 'slot_taken'}
            self.con.execute('INSERT INTO bookings VALUES(?,?,?,?,?,?,?,?,?,?)', (
                booking_id, customer_id, pending['provider_id'], pending['service_id'],
                pending['area'], pending['date'], pending['slot'], 'Confirmed', pending['quote'], now
            ))
            self.con.execute('INSERT INTO slot_reservations(provider_id,date,slot,booking_id) VALUES(?,?,?,?)',
                (pending['provider_id'], pending['date'], pending['slot'], booking_id))
            self.con.commit()
            return {'ok': True, 'booking_id': booking_id}
        except Exception:
            self.con.rollback()
            return {'ok': False, 'reason': 'save_failed'}

    def cancel_booking(self, booking_id: str, customer_id: str) -> bool:
        self.con.execute('BEGIN IMMEDIATE')
        row = self.con.execute('SELECT status FROM bookings WHERE booking_id=? AND customer_id=?',
                               (booking_id, customer_id)).fetchone()
        if not row or row['status'] == 'Cancelled':
            self.con.rollback()
            return False
        self.con.execute("UPDATE bookings SET status='Cancelled' WHERE booking_id=? AND customer_id=?",
                         (booking_id, customer_id))
        self.con.execute('DELETE FROM slot_reservations WHERE booking_id=?', (booking_id,))
        self.con.commit()
        return True


class HealthAppointmentsAgent(HomeServicesAgent):
    name = 'Health Appointments Agent'


class PolicySupportAgent:
    name = 'Policy & Support Agent'

    def __init__(self, connection=None):
        self.con = connection

    def retrieve_grounded_policy(self, question: str) -> str:
        raw = POLICY_PATH.read_text(encoding='utf-8')
        q = question.lower()
        if any(x in q for x in ['refund', 'no show', 'no-show', 'money back']):
            terms = ['## Refunds', '## Cancellations & rescheduling']
        elif any(x in q for x in ['cancel', 'reschedul']):
            terms = ['## Cancellations & rescheduling']
        elif any(x in q for x in ['price', 'quote', 'charge', 'expensive']):
            terms = ['## Pricing']
        elif any(x in q for x in ['payment', 'deducted', 'wallet', 'jazzcash', 'easypaisa', 'raast']):
            terms = ['## Payments']
        elif any(x in q for x in ['verified', 'female provider', 'safety', 'safe']):
            terms = ['## Safety']
        elif any(x in q for x in ['support', 'human', 'complaint', 'urgent']):
            terms = ['## Support hours & escalation']
        else:
            terms = ['# Sahulat Help Centre']
        selected: list[str] = []
        active = False
        for line in raw.splitlines():
            if line.startswith('#'):
                active = line in terms or (terms == ['# Sahulat Help Centre'] and line.startswith('## '))
            if active:
                selected.append(line)
        return '\n'.join(selected).strip() or raw


class WalletSafetyAgent:
    name = 'Wallet Safety Agent'

    def __init__(self, connection, session_limit_pkr: int = 10_000):
        self.con = connection
        self.session_limit_pkr = session_limit_pkr

    def charge_simulated_wallet(self, session_id: str, amount_pkr: int, booking_id: str | None = None) -> dict:
        """Atomically apply a confirmed simulated charge under the session cap."""
        payment_id = 'SP' + uuid.uuid4().hex[:8].upper()
        now = datetime.now().isoformat(timespec='seconds')
        try:
            self.con.execute('BEGIN IMMEDIATE')
            updated = self.con.execute('''UPDATE sessions
                SET spent_pkr=spent_pkr+?, updated_at=?
                WHERE session_id=? AND spent_pkr+?<=?''',
                (amount_pkr, now, session_id, amount_pkr, self.session_limit_pkr))
            if updated.rowcount != 1:
                self.con.rollback()
                return {'ok': False, 'reason': 'spend_limit'}
            self.con.execute('INSERT INTO payments VALUES(?,?,?,?,?,?,?)',
                (payment_id, booking_id, session_id, amount_pkr, 'Sahulat Wallet', 'Simulated successful', now))
            spent = self.con.execute('SELECT spent_pkr FROM sessions WHERE session_id=?', (session_id,)).fetchone()['spent_pkr']
            self.con.commit()
            return {'ok': True, 'payment_id': payment_id, 'spent_pkr': int(spent)}
        except Exception:
            self.con.rollback()
            return {'ok': False, 'reason': 'save_failed'}
