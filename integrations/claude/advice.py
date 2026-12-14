"""Optional Claude Code hook. Print fixed guidance only. Never retain hook input."""
import json
import re
import sys


def family(value):
    if isinstance(value, str):
        match = re.fullmatch(r"(?:claude-)?(sonnet|haiku|opus|fable)(?:[-.][0-9]+)*", value.lower())
        if match:
            return match[1]
    return "unknown"


def advice(event):
    kind = event.get("hook_event_name")
    if kind == "UserPromptSubmit":
        text = event.get("prompt","").lower()
        if re.search(r"\b(debug|trace|diagnose|regression|stack trace)\b",text):
            return "Investigate the first divergence. Ambiguous diagnosis requires judgment."
        if re.search(r"\b(agentic-engineering|refactor|code review|review the diff|unit tests?|pull request)\b",text):
            return "Consider agentic-engineering. Keep coupled work together and verify the result."
        if re.search(r"\b(find|locate|list)\b.*\b(callers|symbols|references)\b",text):
            return "Bounded lookup. Use a scout only if isolation saves effort."
    if kind == "PostToolUse" and event.get("tool_name") in ("Agent","Task"):
        asked = family(event.get("tool_input",{}).get("model"))
        seen = family(event.get("tool_response",{}).get("resolvedModel"))
        note = f"Worker requested {asked}, observed {seen} at host report."
        if asked not in ("sonnet","haiku") or seen not in (asked,"unknown"):
            note += " Policy conflict, pause and reconcile effects."
        return note


if __name__ == "__main__":
    result = {}
    try:
        payload = json.load(sys.stdin)
        message = advice(payload)
        if message:
            result = {"hookSpecificOutput":{"hookEventName":payload["hook_event_name"],
                                            "additionalContext":message}}
    except (ValueError, TypeError, AttributeError, RecursionError):
        pass
    print(json.dumps(result))
