import json
from agent.config import MAX_ITERATIONS, APPROVE_MODE
from agent.registry import REGISTRY, Risk, NEEDS_APPROVAL, describe_tools
from agent import tools            # noqa: F401  (registers the tools)
from agent.guards import input_guard, output_guard
from agent.audit import Audit
from agent.llm import ask_json

PROMPT = """You are a customer-support agent. Solve the task using the tools.
Tools:
{tools}

Reply with ONE JSON object only:
  {{"tool": "<tool name>", "args": {{...}}}}   to call a tool
  {{"final": "<answer for the user>"}}         when the task is done

Rules:
- Use only the listed tools and their exact parameter names.
- Never invent customer data; use get_customer or search_knowledge_base.
- For policy questions use search_knowledge_base and keep its sources in your answer.
- If a step is rejected by the user, do not retry it; explain in your final answer.

Task: {task}

Steps so far:
{history}
"""

def get_approval(tool_name, args, scripted):
    if APPROVE_MODE == "ask" or scripted is None:
        return input(f"  APPROVAL needed: {tool_name} {json.dumps(args)} [y/N]: ").strip().lower() == "y"
    return scripted

def run_agent(task: str, run_id: str, approve: bool | None = None) -> str:
    audit = Audit(run_id)
    audit.log("task_received", task=task)

    ok, reason = input_guard(task)
    audit.log("input_guard", passed=ok, reason=reason)
    if not ok:
        msg = f"Request blocked: {reason}."
        audit.log("final_answer", answer=msg)
        return msg

    history = []
    for i in range(1, MAX_ITERATIONS + 1):
        try:
            step = ask_json(PROMPT.format(tools=describe_tools(), task=task,
                                          history="\n".join(history) or "(none)"))
        except Exception as e:
            audit.log("llm_error", error=str(e))
            return "Sorry, the assistant could not complete this request."

        if "final" in step:
            clean, issues = output_guard(str(step["final"]))
            audit.log("output_guard", issues=issues)
            audit.log("final_answer", answer=clean, iterations=i)
            return clean

        name, args = step.get("tool"), step.get("args", {})
        t = REGISTRY.get(name)
        if not t or set(args) != set(t.params):
            audit.log("tool_rejected", tool=name, args=args, reason="unknown tool or bad args")
            history.append(f"{i}. invalid tool call {name} {args}")
            continue

        audit.log("tool_requested", tool=name, risk=t.risk.value, args=args)

        if t.risk in NEEDS_APPROVAL:
            approved = get_approval(name, args, approve)
            audit.log("approval", tool=name, approved=approved)
            if not approved:
                history.append(f"{i}. {name} REJECTED by user")
                continue
        elif t.risk == Risk.WRITE:
            print(f"  [NOTIFY] write action: {name} {json.dumps(args)}")
            audit.log("notify", tool=name)

        try:
            result = t.fn(**args)
        except Exception as e:
            result = {"error": str(e)}
        audit.log("tool_result", tool=name, result=result)
        history.append(f"{i}. {name}({json.dumps(args)}) -> {json.dumps(result)[:600]}")

    audit.log("max_iterations", limit=MAX_ITERATIONS)
    return "I could not finish within the step limit."