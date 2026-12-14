"""Provider-neutral model policy loaded from the reviewed JSON registries."""
from compatibility import audit

REGISTRY = audit()
ROLES = {"scout", "mechanic", "builder", "debugger", "verifier"}
SESSIONS = {m["main"]: (provider, m) for provider, data in REGISTRY.items()
            for m in data["models"] if m["main"] and not m["deprecated"]}
MAINS = set(SESSIONS) | {"unknown"}
MODELS = {role: m["id"] for m in REGISTRY["claude"]["models"]
          if not m["deprecated"] for role in m["roles"]}
EFFORTS = {"low": "low", "medium": "medium", "high": "high",
           "extra high": "xhigh", "extra-high": "xhigh", "extra": "xhigh", "xhigh": "xhigh", "Extra High": "xhigh"}


def normalize(provider, model):
    if not isinstance(model, str):
        return None
    value = model.strip().lower()
    for entry in REGISTRY[provider]["models"]:
        valid = {entry["id"], *entry["aliases"]}
        valid.update(entry["id"]+"-"+e for e in entry["efforts"])
        if not entry["deprecated"] and value in valid:
            return entry["id"]
    return None


def allowed(main, role, model, approved=()):
    """An available model must also satisfy the reviewed role and host policy."""
    if main not in SESSIONS or role not in ROLES or not isinstance(model, str):
        return False
    provider, session = SESSIONS[main]
    if not session["delegation"] or (session["execution"] == "mechanical"
                                      and role not in session["roles"]):
        return False
    if provider == "codex":
        entry = next((m for m in REGISTRY["codex"]["models"]
                      if model.lower() in {m["id"], *m["aliases"]}), session)
        return not entry["deprecated"] and role in entry["roles"] and model in approved and not any(
            token in model.lower() for token in ("opus","fable","premium","inherit","auto","gemini","claude"))
    for entry in REGISTRY[provider]["models"]:
        if entry["deprecated"] or role not in entry["roles"]:
            continue
        if provider == "claude" and model == entry["id"]:
            return True
        if provider == "gemini" and model in approved and model in {
                entry["id"]+"-"+e for e in entry["efforts"]}:
            return True
    return False


def can_execute(main, role):
    if main not in SESSIONS or role not in ROLES:
        return False
    session = SESSIONS[main][1]
    return session["execution"] == "all" or (
        session["execution"] == "mechanical" and role in session["roles"])


def identity_matches(requested_model, observed_model, requested_effort=None, observed_effort=None):
    """Return (matches, reason); unknown observations never count as a match."""
    if not isinstance(observed_model, str) or not observed_model:
        return False, "observed model unavailable"
    if requested_model != observed_model:
        return False, "model mismatch"
    if requested_effort is not None and requested_effort != observed_effort:
        return False, "effort mismatch or unavailable"
    return True, "matched"


def tier(main, model):
    """Return execution tier from registry metadata, never from name guessing.

    Unknown approved Codex models use the engineering tier as a conservative
    default. Unknown/unapproved models on other providers return None.
    """
    if not isinstance(model, str):
        return None
    if main == "codex":
        candidate = model.strip().lower()
        for entry in REGISTRY["codex"]["models"]:
            if not entry["deprecated"] and candidate in {entry["id"], *entry["aliases"]}:
                return entry["tier"]
        return "engineering"
    if main not in SESSIONS or not isinstance(model, str):
        return None
    provider = SESSIONS[main][0]
    candidate = model.strip().lower()
    for entry in REGISTRY[provider]["models"]:
        if entry["deprecated"]:
            continue
        identifiers = {entry["id"], *entry["aliases"]}
        identifiers.update(entry["id"] + "-" + effort for effort in entry["efforts"])
        if candidate in identifiers:
            return entry.get("tier")
    return None


def validate_worker_identity(main, model, observed, effort, status):
    if SESSIONS[main][0] != "gemini":
        return True
    if effort != "default" and not model.endswith("-" + effort):
        return False
    return status not in ("returned", "accepted") or identity_matches(model, observed)[0]
