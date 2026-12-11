import time

from openai import OpenAI

import config

_client = OpenAI(api_key=config.API_KEY, base_url=config.BASE_URL)


def chat(messages, json_mode=False, temperature=0.0, retries=5):
    """One LLM call. Returns text, tokens, cost (USD) and latency (seconds)."""
    last_error = None
    for attempt in range(retries):
        try:
            time.sleep(config.DELAY)  # gentle throttle for free-tier rate limits
            kwargs = dict(model=config.MODEL, messages=messages, temperature=temperature)
            if json_mode:
                kwargs["response_format"] = {"type": "json_object"}
            start = time.perf_counter()
            resp = _client.chat.completions.create(**kwargs)
            latency = time.perf_counter() - start

            usage = resp.usage
            tokens_in = usage.prompt_tokens if usage else 0
            tokens_out = usage.completion_tokens if usage else 0
            cost = (tokens_in * config.PRICE_IN + tokens_out * config.PRICE_OUT) / 1_000_000
            return {
                "text": resp.choices[0].message.content or "",
                "tokens_in": tokens_in,
                "tokens_out": tokens_out,
                "cost": cost,
                "latency": latency,
            }
        except Exception as exc:  # rate limit, network, 5xx
            last_error = exc
            time.sleep(2 ** attempt)
    raise RuntimeError(f"LLM call failed after {retries} attempts: {last_error}")