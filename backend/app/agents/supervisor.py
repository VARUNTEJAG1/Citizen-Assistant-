import re

from app.agents.common import db_of, trace
from app.agents.messages import t
from app.models import User
from app.rag.lang import detect_language
from app.rag.service_match import infer_service_code

_CANCEL = re.compile(r"(?i)^\s*(cancel|stop|exit|quit)\b|^\s*(రద్దు|ఆపు)")
_REF = re.compile(r"\bSBX-[A-Z0-9]+-\d{8}-[A-Z0-9]{6}\b", re.I)
RULES = [
    ("help", r"(?i)^\s*(hi|hello|hey|help|namaste|menu)\W*$|^\s*(నమస్కారం|హలో|సహాయం)\W*$"),
    ("track", r"(?i)\bstatus\b|\btrack\b|where is my|స్థితి|ట్రాక్|\bSBX-"),
    ("document_check", r"(?i)(check|read|process|verify) (my )?(uploaded )?document|i('ve| have)? uploaded|అప్‌లోడ్ చేశాను|పత్రం(ను)? తనిఖీ"),
    ("cancel_appt", r"(?i)cancel.{0,20}(appointment|booking|slot)|(appointment|అపాయింట్).{0,25}(రద్దు)|రద్దు.{0,25}అపాయింట్"),
    ("reschedule", r"(?i)reschedule|change.{0,15}(appointment|slot)|అపాయింట్.{0,25}మార్చ"),
    ("book", r"(?i)\bappointment\b|\bbook\b|\bslot\b|అపాయింట్"),
    ("pay", r"(?i)\bpay(ment)?\b|చెల్లించ|చెల్లింపు"),
    ("apply", r"(?i)\bapply\b|\bapplication\b|దరఖాస్తు"),
]
QUESTIONY = {"book", "pay", "apply"}  # a question mark turns these into information requests


def resolve_language(prev: str | None, text: str, default: str, in_flow: bool = False) -> str:
    if in_flow and prev:
        return prev  # answers to form questions (names, references) say nothing about the language
    letters = [c for c in text if c.isalpha()]
    if any("\u0c00" <= c <= "\u0c7f" for c in letters):
        return "te" if detect_language(text) == "te" else (prev or default)
    if len(letters) >= 6:
        return "en"
    return prev or default  # short replies like "yes" or "12/04/1995" keep the conversation language


def classify(text: str, state) -> str:
    flow, awaiting = state.get("flow"), state.get("awaiting_field")
    if flow and awaiting:
        if _CANCEL.search(text):
            return "cancel_flow"
        if re.search(RULES[2][1], text):
            return "document_check"
        if "?" in text and flow == "apply" and awaiting not in ("__service__",):
            return "info"
        return {"apply": "apply", "book": "appointment", "reschedule": "appointment"}[flow]
    for intent, pattern in RULES:
        if re.search(pattern, text):
            if intent in QUESTIONY and ("?" in text or "？" in text):
                return "info"
            return intent
    return "info"


def supervisor(state, config):
    db = db_of(config)
    text = state["input"]
    user = db.get(User, __import__("uuid").UUID(state["user_id"]))
    in_flow = bool(state.get("flow") and state.get("awaiting_field"))
    lang = resolve_language(state.get("language"), text, user.preferred_language if user else "en", in_flow)
    intent = classify(text, state)
    code = infer_service_code(db, text) or None
    update = {"language": lang, "intent": intent}
    if code and intent in ("apply", "book", "pay", "info", "appointment") and not (state.get("awaiting_field") and intent == "apply" and state["awaiting_field"] != "__service__"):
        update["active_service_code"] = code
    ref = _REF.search(text)
    update["tool_results"] = {"reference": ref.group().upper()} if ref else {}
    trace(db, {**state, **update}, "supervisor", "intent_classified", details={"language": lang, "service": code})
    return update


NODE_FOR = {
    "info": "rag_retrieval", "apply": "application_filling", "appointment": "appointment_booking",
    "book": "appointment_booking", "reschedule": "appointment_booking", "cancel_appt": "appointment_booking",
    "pay": "payment", "track": "application_tracking", "document_check": "document_processing",
    "help": "assistant_help", "cancel_flow": "flow_control",
}


def route_intent(state) -> str:
    return NODE_FOR[state["intent"]]


def assistant_help(state, config):
    return {"reply": t("help", state["language"])}


def flow_control(state, config):
    db = db_of(config)
    trace(db, state, "supervisor", "flow_cancelled")
    return {"reply": t("flow_cancelled", state["language"]), "flow": None, "awaiting_field": None, "options": [],
            "pending_action": None}
