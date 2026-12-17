import json, os, re

import streamlit as st
from groq import Groq

from services import SERVICES

def setting(name, default=""):
    try:
        return st.secrets[name]
    except Exception:
        return os.getenv(name, default)

def redact(text):
    return re.sub(r"\d{5}-?\d{7}-?\d", "[CNIC removed]", text)

def ask(system, user, as_json=False):
    client = Groq(api_key=setting("GROQ_API_KEY"), timeout=30)
    extra = {"response_format": {"type": "json_object"}} if as_json else {}
    r = client.chat.completions.create(
        model=setting("GROQ_MODEL", "openai/gpt-oss-20b"),
        messages=[{"role": "system", "content": system}, {"role": "user", "content": redact(user)}],
        **extra)
    return r.choices[0].message.content

def route(request):
    """Agent step: pick the service and which conditions apply."""
    catalog = {n: list(s["questions"]) for n, s in SERVICES.items()}
    out = json.loads(ask(
        "You route Pakistani paperwork requests. Catalog (service: yes/no questions): "
        f"{json.dumps(catalog)}. Return JSON with keys service (exact catalog name or null), "
        "yes (questions the user clearly answered yes to, exact text), reply (1-3 sentences in the "
        "user's language; ask about unanswered questions; if unsupported, say so). "
        "Never state fees or requirements.", request, as_json=True))
    service = out.get("service") if out.get("service") in SERVICES else None
    yes = [q for q in out.get("yes") or [] if service and q in SERVICES[service]["questions"]]
    return service, yes, str(out.get("reply", ""))

def explain(service, issues, urdu):
    return ask(
        "Explain how to fix these paperwork problems in short, plain "
        f"{'Urdu' if urdu else 'English'}. Do not invent fees, rules or documents. "
        "If unsure, tell the user to confirm with the office.",
        f"Service: {service}\nProblems: {issues}")
