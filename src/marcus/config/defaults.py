"""
Single source of configuration defaults for Marcus.

These are plain UPPERCASE module constants and this file is the reference for
every available setting. To override any of them, create a `config.py` in your
project folder and redefine the constant there.

That `config.py` is plain Python, so you can read `.env` / `os.environ` yourself
if you want.
"""

# Public address Marcus is reachable at (protocol, host, port).
# Must be set in production so Marcus is aware of its own address.
URL = "http://localhost:8121"

# Network interface the server listens on. The default accepts connections from
# this machine only. Set "0.0.0.0" to expose Marcus to your network.
HOST = "127.0.0.1"

# Database connection. Supports sqlite and postgresql.
# e.g. "postgresql://user:password@localhost/dbname"
SQL = "sqlite:///data/core/core.db"

# Master API key and JWT signing secret. When your config.py does not define
# them, random values are generated on first run and stored in `secrets.json` in
# the project folder. Setting API_KEY = None in config.py disables key auth
# entirely (JWT-only; no open gate).
API_KEY = None
JWT_SECRET = None

# JWT token lifetime (in minutes).
JWT_EXPIRE_MINUTES = 60 * 24  # 1 day

# Self-reload during development (turn off in production).
DEBUG = True

# Log level: DEBUG | INFO | WARNING | ERROR | CRITICAL
LOG_LEVEL = "INFO"

# Uvicorn/FastAPI operating behind an https proxy.
HTTPS_PROXY_MODE = False
# Comma separated list of IPs to trust with proxy headers ("*" trusts all).
CORS_FORWARDED_ALLOW_IPS = "*"

# CORS.
CORS_ENABLED = True
# Comma separated list of other origins allowed to call the API from a browser.
# Empty means none: the bundled web UI is same-origin and does not need CORS.
# "*" allows every origin, without cookies.
CORS_ALLOWED_ORIGINS = ""

# Default LLM and embedder, as a "provider:model" string (e.g. "openai:gpt-4o",
# "ollama:llama3.2"). "default:default" is the keyless built-in fallback — a fresh
# install answers with a clear "configure me" message instead of crashing.
# CoreSettings starts from these; the settings page can override and persist them.
DEFAULT_LLM = "default:default"
DEFAULT_EMBEDDER = "default:default"
