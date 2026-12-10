from agent.registry import tool, Risk
from agent.rag_tool import ask_rag

CUSTOMERS = {
    "C001": {"name": "Asha Rao", "email": "asha.rao@example.com", "plan": "Annual", "status": "active"},
    "C002": {"name": "Ravi Kumar", "email": "ravi.kumar@example.com", "plan": "Monthly", "status": "active"},
}
TICKETS = {}
DRAFTS = {}
OUTBOX = []

@tool("search_knowledge_base", "Answer a question from the client documents (RAG) with sources",
      Risk.READ, {"question": "the question to answer"})
def search_knowledge_base(question):
    return ask_rag(question)

@tool("get_customer", "Look up a customer record by id", Risk.READ,
      {"customer_id": "e.g. C001"})
def get_customer(customer_id):
    c = CUSTOMERS.get(customer_id)
    return c if c else {"error": f"customer {customer_id} not found"}

@tool("create_ticket", "Create a support ticket for a customer", Risk.WRITE,
      {"customer_id": "customer id", "subject": "short subject", "details": "details"})
def create_ticket(customer_id, subject, details):
    tid = f"T-{len(TICKETS) + 1}"
    TICKETS[tid] = {"customer_id": customer_id, "subject": subject, "details": details}
    return {"ticket_id": tid}

@tool("draft_email", "Save an email draft (does not send)", Risk.WRITE,
      {"to": "recipient email", "subject": "subject", "body": "body text"})
def draft_email(to, subject, body):
    did = f"D-{len(DRAFTS) + 1}"
    DRAFTS[did] = {"to": to, "subject": subject, "body": body}
    return {"draft_id": did}

@tool("send_email", "Send a saved draft to the customer", Risk.SEND,
      {"draft_id": "id returned by draft_email"})
def send_email(draft_id):
    d = DRAFTS.get(draft_id)
    if not d:
        return {"error": "draft not found"}
    OUTBOX.append(d)
    return {"status": "SENT", "to": d["to"]}

@tool("delete_ticket", "Delete a ticket permanently", Risk.DELETE,
      {"ticket_id": "e.g. T-1"})
def delete_ticket(ticket_id):
    return {"deleted": ticket_id} if TICKETS.pop(ticket_id, None) else {"error": "ticket not found"}