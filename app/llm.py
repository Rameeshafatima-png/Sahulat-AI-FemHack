"""Optional Gemini language parser for natural-language booking details.

The model only extracts candidate fields. It never calls tools, books, cancels,
or authorizes payments. All extracted values are checked against local data.
"""
from __future__ import annotations

import json
import os
import re

try:
    from google import genai
except Exception:  # Optional dependency; deterministic parser remains available.
    genai = None


def is_llm_enabled() -> bool:
    return bool(genai and os.getenv('GEMINI_API_KEY', '').strip())


def _redact(text: str) -> str:
    text = re.sub(r'(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b', '[REDACTED_EMAIL]', text)
    text = re.sub(r'(?<!\d)(?:\+92|0)?3\d{9}(?!\d)', '[REDACTED_PHONE]', text)
    text = re.sub(r'\b\d{5}-\d{7}-\d\b', '[REDACTED_ID]', text)
    return text[:1200]


def extract_booking_fields(message: str, service_names: list[str], areas: list[str]) -> dict:
    """Return validated service/area/date/slot candidates, or an empty dict."""
    if not is_llm_enabled():
        return {}
    # Do not send messages that appear to contain a precise address or contact details.
    if re.search(r'(?i)\b(address|house no|flat no|street|road|plot|apartment|phone|mobile|email|cnic)\b', message):
        return {}
    prompt = f'''You are a structured field extractor for a Karachi household service booking app.
Return ONLY one JSON object with keys service_name, area, date, slot, language.
Use null for any field that is not explicitly stated or confidently understood.
Do not invent values. Do not answer the user. Do not perform any action.
service_name must be one of: {json.dumps(service_names)}
area must be one of: {json.dumps(areas)}
date must be YYYY-MM-DD in 2026 and must not be inferred if ambiguous.
slot must be 24-hour HH:MM. Convert clear expressions such as 3 pm to 15:00.
language must be English or Roman Urdu.
User message: {_redact(message)}'''
    try:
        client = genai.Client(api_key=os.environ['GEMINI_API_KEY'])
        model = os.getenv('GEMINI_MODEL', 'gemini-2.5-flash')
        response = client.models.generate_content(model=model, contents=prompt)
        raw = (getattr(response, 'text', None) or '').strip()
        raw = re.sub(r'^```(?:json)?\s*|\s*```$', '', raw, flags=re.I)
        data = json.loads(raw)
        if not isinstance(data, dict):
            return {}
        result = {}
        if data.get('service_name') in service_names:
            result['service_name'] = data['service_name']
        if data.get('area') in areas:
            result['area'] = data['area']
        day = data.get('date')
        if isinstance(day, str) and re.fullmatch(r'2026-12-(0[6-9]|1[0-2])', day):
            result['date'] = day
        slot = data.get('slot')
        if isinstance(slot, str) and re.fullmatch(r'(09|11|13|15|17|19):00', slot):
            result['slot'] = slot
        if data.get('language') in ('English', 'Roman Urdu'):
            result['language'] = data['language']
        return result
    except Exception:
        # An LLM outage, quota error or malformed response must not break booking.
        return {}
