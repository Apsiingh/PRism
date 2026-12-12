import hashlib
import hmac
from backend.webhook_receiver.validator import verify_github_signature


def test_verify_github_signature_valid_and_invalid():
    secret = "my-secret"
    payload = b'{"action":"opened"}'
    sig = "sha256=" + hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()

    assert verify_github_signature(payload, sig, secret) is True
    assert verify_github_signature(payload, "sha256=deadbeef", secret) is False
    assert verify_github_signature(payload, None, secret) is False
