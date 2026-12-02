import json
import time
import uuid
from fastapi import Request
from app.auth import decode_token


async def request_logger(request: Request, call_next):
    request_id = uuid.uuid4().hex[:8]
    request.state.request_id = request_id

    user_id = tenant_id = None
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        user_id, tenant_id = decode_token(auth[7:])
    request.state.user_id = user_id
    request.state.tenant_id = tenant_id

    start = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        response.headers["X-Request-ID"] = request_id
        return response
    finally:
        duration_ms = int((time.perf_counter() - start) * 1000)
        print(json.dumps({
            "request_id": request_id,
            "user_id": user_id,
            "tenant_id": tenant_id,
            "method": request.method,
            "path": request.url.path,
            "status": status,
            "duration_ms": duration_ms,
        }), flush=True)