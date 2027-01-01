from __future__ import annotations

import json
import os
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken
from loguru import logger

_SECRET_DIR = Path("../../.mlsc")
_KEY_FILE = "secrets.key"
_STORE_FILE = "secrets.json"
_GROK_KEY_NAME = "grok_api_key"
_ENV_KEY_NAME = "XAI_API_KEY"
_MIN_KEY_LENGTH = 16
_MAX_KEY_LENGTH = 256


def normalize_api_key(value: str) -> str | None:
    """Return a trimmed API key when it looks usable."""
    key = value.strip()
    if not key or any(character.isspace() for character in key):
        return None
    if not _MIN_KEY_LENGTH <= len(key) <= _MAX_KEY_LENGTH:
        return None
    return key


class SecretStore:
    """Store API keys encrypted beside the MLSC config, outside the git repo."""

    def __init__(self, secret_dir: Path | None = None) -> None:
        self._secret_dir = (secret_dir or _SECRET_DIR).resolve()
        self._key_path = self._secret_dir / _KEY_FILE
        self._store_path = self._secret_dir / _STORE_FILE

    def grok_key_status(self) -> dict:
        """Return whether a Grok API key is available, without returning the key."""
        stored = self._read_grok_api_key() is not None
        environment = bool(os.environ.get(_ENV_KEY_NAME, "").strip())
        source = None
        if environment:
            source = "environment"
        elif stored:
            source = "stored"
        return {
            "configured": stored or environment,
            "stored": stored,
            "source": source,
        }

    def get_grok_api_key(self) -> str | None:
        """Return the environment key when set, otherwise the stored key."""
        environment_key = normalize_api_key(os.environ.get(_ENV_KEY_NAME, ""))
        if environment_key:
            return environment_key
        return self._read_grok_api_key()

    def set_grok_api_key(self, api_key: str) -> bool:
        """Encrypt and save a Grok API key. Return False when the key is invalid."""
        normalized = normalize_api_key(api_key)
        if normalized is None:
            return False

        payload = self._read_store()
        payload[_GROK_KEY_NAME] = self._fernet().encrypt(normalized.encode("utf-8")).decode("ascii")
        self._write_store(payload)
        logger.info("Saved an encrypted Grok API key.")
        return True

    def clear_grok_api_key(self) -> None:
        """Remove the stored Grok API key."""
        payload = self._read_store()
        if _GROK_KEY_NAME not in payload:
            return
        payload.pop(_GROK_KEY_NAME, None)
        self._write_store(payload)
        logger.info("Cleared the stored Grok API key.")

    def _read_grok_api_key(self) -> str | None:
        """Decrypt the stored Grok API key when it is present."""
        token = self._read_store().get(_GROK_KEY_NAME)
        if not isinstance(token, str) or not token:
            return None
        try:
            return normalize_api_key(self._fernet().decrypt(token.encode("ascii")).decode("utf-8"))
        except (InvalidToken, ValueError, OSError):
            logger.warning("The stored Grok API key could not be decrypted.")
            return None

    def _fernet(self) -> Fernet:
        """Return the Fernet helper, creating a private key file when needed."""
        if not self._key_path.exists():
            self._write_private(self._key_path, Fernet.generate_key())
        return Fernet(self._key_path.read_bytes().strip())

    def _read_store(self) -> dict:
        """Read the encrypted secret file, returning an empty mapping when missing."""
        if not self._store_path.exists():
            return {}
        try:
            payload = json.loads(self._store_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            logger.warning("The secret store could not be read.")
            return {}
        return payload if isinstance(payload, dict) else {}

    def _write_store(self, payload: dict) -> None:
        """Write the encrypted secret file with owner-only permissions."""
        self._write_private(self._store_path, json.dumps(payload, indent=2).encode("utf-8"))

    def _write_private(self, path: Path, data: bytes) -> None:
        """Atomically write a file that only the owner can read."""
        self._secret_dir.mkdir(parents=True, exist_ok=True)
        temporary_path = path.with_name(f"{path.name}.tmp")
        file_descriptor = os.open(temporary_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        try:
            os.write(file_descriptor, data)
        finally:
            os.close(file_descriptor)
        temporary_path.chmod(0o600)
        temporary_path.replace(path)
        path.chmod(0o600)
