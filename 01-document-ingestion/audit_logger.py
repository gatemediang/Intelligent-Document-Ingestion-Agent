import logging, json
from datetime import datetime, timezone
from pathlib import Path

Path("logs").mkdir(exist_ok=True)
_logger = logging.getLogger("pls.audit")
_logger.setLevel(logging.INFO)
_h = logging.FileHandler("logs/audit.jsonl")
_h.setFormatter(logging.Formatter("%(message)s"))
_logger.addHandler(_h)

def log_ai_call(project, action, case_id=None, doc_name=None,
                model="claude-sonnet-4-5", tokens_in=0, tokens_out=0,
                result_summary="", pii_present=False):
    _logger.info(json.dumps({
        "ts": datetime.now(timezone.utc).isoformat(),
        "project": project, "action": action,
        "case_id": case_id, "document": doc_name,
        "model": model, "tokens_in": tokens_in, "tokens_out": tokens_out,
        "result_summary": result_summary, "pii_present": pii_present
    }))
