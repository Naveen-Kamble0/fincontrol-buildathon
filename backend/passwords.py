from pwdlib import PasswordHash


class PasswordError(Exception):
    """Raised when password hashing or verification fails."""


password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """
    Create a secure one-way password hash.

    Plaintext passwords are never stored.
    """

    if not password:
        raise PasswordError(
            "Password cannot be empty."
        )

    return password_hash.hash(password)


def verify_password(
    password: str,
    password_hash_value: str,
) -> bool:
    """
    Verify a plaintext password against a stored hash.
    """

    if not password or not password_hash_value:
        return False

    try:
        return password_hash.verify(
            password,
            password_hash_value,
        )
    except Exception:
        return False