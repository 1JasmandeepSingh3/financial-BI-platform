"""Reads settings from backend/.env so secrets stay out of the code."""

import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BACKEND_DIR / ".env")

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL is missing. Copy backend/.env.example to backend/.env "
        "and fill in your MySQL password."
    )

# True means the browser only sends the login cookie over https. Set it on the live site.
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"
