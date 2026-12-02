import time


def send_welcome_email(email: str):
    print(f"[background] welcome email started to={email}", flush=True)
    time.sleep(2)  # pretend to talk to an email server
    print("[background] welcome email sent", flush=True)