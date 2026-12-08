"""Print Webhook Delivery Journal."""
import argparse
import json
import sys
from pathlib import Path
import hmac
from hashlib import sha256

DEMO_KEY = b"synthetic-print-webhook"


class Receiver:
    """Verify signatures over the body before simulating a printer response."""

    def __init__(self, failures):
        """Track how many valid messages to decline."""
        self.failures = failures
        self.received = []

    def accept(self, body, signature):
        """Validate raw bytes and accept a notice once the simulator is ready."""
        authentic = hmac.compare_digest(signature, hmac.digest(DEMO_KEY, body, sha256))
        if not authentic:
            return 401, False
        if self.failures:
            self.failures -= 1
            return 503, True
        self.received.append(json.loads(body)["id"])
        return 200, True


def run(data):
    """Retry a signed print event at due ticks and report its delivery journal."""
    event = data["event"]
    delay, max_attempts, failures = data["delay"], data["max_attempts"], data["failures"]
    if any(type(value) is not int for value in (delay, max_attempts, failures)) or (
            delay < 1 or max_attempts < 1 or failures < 0):
        raise ValueError("invalid retry settings")
    body = json.dumps(event, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    signature = hmac.digest(DEMO_KEY, body, sha256)
    receiver = Receiver(failures)
    journal, due, previous = [], 0, -1
    status = "pending"
    for tick in data["ticks"]:
        if type(tick) is not int or tick <= previous:
            raise ValueError("ticks must be strictly increasing")
        previous = tick
        if tick < due:
            continue
        received = body + b" " if data.get("simulate_modified_body") else body
        code, verified = receiver.accept(received, signature)
        journal.append({"event": event["id"], "tick": tick, "http": code, "valid_signature": verified})
        if code == 200:
            status = "delivered"
            break
        if code == 401 or len(journal) >= max_attempts:
            status = "failed"
            break
        due = tick + delay
    return {"status": status, "journal": journal, "received": receiver.received, "utf8_body": body.decode("utf-8")}


def main():
    """Read one JSON scenario and print its result."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        result = run(json.loads(args.input.read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(error, file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0
