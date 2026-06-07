import os


def notify(message: str) -> None:
    """Print to stdout and optionally send an SMS via Twilio."""
    print(f"[notify] {message}")

    sid = os.getenv("TWILIO_ACCOUNT_SID")
    if not sid:
        return

    try:
        from twilio.rest import Client
        client = Client(sid, os.environ["TWILIO_AUTH_TOKEN"])
        client.messages.create(
            body=message,
            from_=os.environ["TWILIO_FROM"],
            to=os.environ["NOTIFY_PHONE"],
        )
    except Exception as e:
        print(f"[notify] SMS failed: {e}")
