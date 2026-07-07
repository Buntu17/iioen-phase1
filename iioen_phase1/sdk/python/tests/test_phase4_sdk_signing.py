from iioen.signing import (
    body_sha256,
    compact_json_bytes,
    hmac_sha256,
    signing_message,
)


def test_compact_json_is_stable():
    left = {
        "b": 2,
        "a": 1,
    }

    right = {
        "a": 1,
        "b": 2,
    }

    assert compact_json_bytes(left) == compact_json_bytes(right)


def test_signature_is_stable_for_same_message():
    body = compact_json_bytes(
        {
            "data": {
                "email": "phase4@example.com",
            }
        }
    )

    digest = body_sha256(body)

    message = signing_message(
        method="POST",
        path="/v1/encrypt",
        timestamp="1780000000",
        nonce="abc123",
        body_hash=digest,
    )

    first = hmac_sha256("secret", message)
    second = hmac_sha256("secret", message)

    assert first == second


def test_signature_changes_when_body_changes():
    first_body = compact_json_bytes(
        {
            "data": {
                "email": "first@example.com",
            }
        }
    )

    second_body = compact_json_bytes(
        {
            "data": {
                "email": "second@example.com",
            }
        }
    )

    first_message = signing_message(
        "POST",
        "/v1/encrypt",
        "1780000000",
        "abc123",
        body_sha256(first_body),
    )

    second_message = signing_message(
        "POST",
        "/v1/encrypt",
        "1780000000",
        "abc123",
        body_sha256(second_body),
    )

    assert hmac_sha256("secret", first_message) != hmac_sha256("secret", second_message)


if __name__ == "__main__":
    test_compact_json_is_stable()
    test_signature_is_stable_for_same_message()
    test_signature_changes_when_body_changes()
    print("Phase 4 SDK signing tests passed.")
