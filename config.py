import os
import secrets

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INSTANCE_DIR = os.path.join(BASE_DIR, 'instance')


def _load_secret_key():
    """Env first, otherwise a generated key persisted with 0600 permissions.

    Never fall back to a hardcoded literal: a published default key lets anyone
    forge a session cookie for a deployment that forgot to set SECRET_KEY.
    """
    configured = os.environ.get('SECRET_KEY')
    if configured:
        return configured

    os.makedirs(INSTANCE_DIR, exist_ok=True)
    path = os.path.join(INSTANCE_DIR, 'secret_key')

    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as fh:
            stored = fh.read().strip()
        if stored:
            return stored

    key = secrets.token_hex(32)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as fh:
        fh.write(key)
    return key


class Config:
    SECRET_KEY = _load_secret_key()
    SQLALCHEMY_DATABASE_URI = 'sqlite:///smartattend.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}
