import json
from datetime import datetime, timezone
from agent.config import AUDIT_FILE
from agent.guards import mask_pii

class Audit:
    def __init__(self, run_id: str):
        self.run_id, self.seq = run_id, 0

    def log(self, event: str, **data):
        self.seq += 1
        # mask PII in the data only, never in run_id/ts/event
        safe = json.loads(mask_pii(json.dumps(data, default=str, ensure_ascii=False)))
        rec = {"run_id": self.run_id, "seq": self.seq,
               "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "event": event, **safe}
        with open(AUDIT_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, default=str, ensure_ascii=False) + "\n")

def read_trail(run_id: str) -> list[dict]:
    rows = [json.loads(l) for l in open(AUDIT_FILE, encoding="utf-8") if l.strip()]
    return [r for r in rows if r["run_id"] == run_id]

def format_trail(run_id: str) -> str:
    out = [f"AUDIT TRAIL  run_id={run_id}", "-" * 70]
    for r in read_trail(run_id):
        extra = {k: v for k, v in r.items() if k not in ("run_id", "seq", "ts", "event")}
        out.append(f"{r['seq']:>2} {r['ts']}  {r['event']:<16} {json.dumps(extra, ensure_ascii=False)}")
    return "\n".join(out)