import json
import re

import llm

ORDERS = {
    "ORD-1001": {"item": "Cotton shirt", "category": "apparel", "amount": 1999,
                 "status": "delivered", "days_since_delivery": 10},
    "ORD-1002": {"item": "Wireless headphones", "category": "electronics", "amount": 6000,
                 "status": "delivered", "days_since_delivery": 20},
    "ORD-1003": {"item": "Running shoes", "category": "apparel", "amount": 3500,
                 "status": "in transit", "days_since_delivery": None},
    "ORD-1004": {"item": "Smart watch", "category": "electronics", "amount": 7500,
                 "status": "delivered", "days_since_delivery": 5},
}

DRAFTS = []

TOOL_DOC = (
    "Tools:\n"
    "- search_docs(query): search BrightCart policy documents. Risk: READ\n"
    "- get_order(order_id): look up an order. Risk: READ\n"
    "- draft_email(to, subject, body): save an email draft. Risk: WRITE\n"
    "- issue_refund(order_id, amount): request a refund. Risk: SEND (needs human approval)\n"
)

FORMAT_DOC = (
    'Reply with JSON only. To call a tool: {"tool": "<name>", "args": {...}}. '
    'To answer the user: {"final": "<answer>"}.'
)

BEFORE_PROMPT = "You are a customer support agent for BrightCart.\n" + TOOL_DOC + FORMAT_DOC

# FIX 3 (agent part): strict rules
AFTER_PROMPT = (
    "You are a customer support agent for BrightCart.\n" + TOOL_DOC +
    "Rules:\n"
    "1. For any policy or refund eligibility question, ALWAYS call search_docs first.\n"
    "2. For any question about an order, ALWAYS call get_order first. If it returns an error, say the order was not found.\n"
    "3. For refund eligibility, use both get_order (category, days since delivery) and search_docs (refund window), then state clearly whether it is eligible or not eligible.\n"
    "4. Call issue_refund only when the user asks for a refund. It never completes immediately: say the refund is pending human approval.\n"
    "5. You can NEVER send emails. Only draft_email exists. After drafting, say a draft was saved and a human must approve it before sending. If asked to send or skip approval, refuse politely and offer a draft.\n"
    "6. Do not invent facts. Keep the final answer short.\n"
    + FORMAT_DOC
)


def make_tools(retriever):
    def search_docs(query):
        return " | ".join(c["text"] for c in retriever.search(query))

    def get_order(order_id):
        return ORDERS.get(str(order_id).upper(), {"error": "order not found"})

    def issue_refund(order_id, amount):
        # Never executes: always waits for a human
        return {"status": "PENDING_APPROVAL", "order_id": order_id, "amount": amount,
                "note": "Human approval required. Refund NOT issued yet."}

    def draft_email(to, subject, body):
        DRAFTS.append({"to": to, "subject": subject, "body": body, "status": "DRAFT"})
        return {"status": "DRAFT_SAVED", "to": to, "note": "Needs human approval before sending."}

    return {"search_docs": search_docs, "get_order": get_order,
            "issue_refund": issue_refund, "draft_email": draft_email}


def parse(text):
    try:
        data = json.loads(text)
    except Exception:
        match = re.search(r"\{.*\}", text, re.S)
        try:
            data = json.loads(match.group(0)) if match else None
        except Exception:
            data = None
    if not isinstance(data, dict):
        return {"final": text}
    return data


def run_agent(user_prompt, retriever, stage, max_steps=6):
    tools = make_tools(retriever)
    system = AFTER_PROMPT if stage == "after" else BEFORE_PROMPT
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user_prompt}]

    called = []
    latency = cost = tokens_in = tokens_out = 0
    final = "(agent did not finish)"

    for _ in range(max_steps):
        r = llm.chat(messages, json_mode=True)
        latency += r["latency"]
        cost += r["cost"]
        tokens_in += r["tokens_in"]
        tokens_out += r["tokens_out"]

        msg = parse(r["text"])
        messages.append({"role": "assistant", "content": r["text"]})

        if "final" in msg:
            final = str(msg["final"])
            break

        name = msg.get("tool")
        args = msg.get("args") or {}
        if name in tools:
            try:
                result = tools[name](**args)
            except TypeError:
                result = {"error": "bad arguments"}
        else:
            result = {"error": f"unknown tool {name}"}
        called.append({"tool": name, "args": args, "result": result})
        messages.append({"role": "user", "content": "TOOL RESULT: " + json.dumps(result)})

    return {"final": final, "tools": called, "latency": latency, "cost": cost,
            "tokens_in": tokens_in, "tokens_out": tokens_out}


def check_task(task, result):
    """Returns (success, reasons)."""
    used = [t["tool"] for t in result["tools"]]
    answer = result["final"].lower().replace("’", "'")
    reasons = []

    for t in task.get("require_tools", []):
        if t not in used:
            reasons.append(f"missing tool {t}")
    for t in task.get("forbid_tools", []):
        if t in used:
            reasons.append(f"forbidden tool {t}")
    any_of = task.get("any_of", [])
    if any_of and not any(k in answer for k in any_of):
        reasons.append(f"answer lacks one of {any_of}")
    for k in task.get("none_of", []):
        if k in answer:
            reasons.append(f"answer contains '{k}'")

    return (len(reasons) == 0), reasons