"""Oddiy JSON saqlash (MVP).

Render bepul tarifida fayl tizimi ephemer — servis qayta ishga tushsa
ma'lumot yo'qolishi mumkin. Bu MVP uchun qabul qilinadi; keyingi bosqichda
PostgreSQL (Render bepul) ga o'tkaziladi. Fayl yo'li DATA_DIR env orqali
o'zgartiriladi.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

DATA_DIR = Path(os.environ.get("DATA_DIR", Path(__file__).parent / "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
PROFILES_FILE = DATA_DIR / "profiles.json"


def _load() -> dict:
    if not PROFILES_FILE.exists():
        return {}
    try:
        return json.loads(PROFILES_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def _save(data: dict) -> None:
    tmp = PROFILES_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(PROFILES_FILE)


def get_profile(user_id: int | str) -> dict:
    return _load().get(str(user_id), {})


def save_profile(user_id: int | str, profile: dict) -> None:
    data = _load()
    data[str(user_id)] = profile
    _save(data)


def get_usage(user_id: int | str, week: str) -> int:
    profile = get_profile(user_id)
    return int(profile.get("usage", {}).get(week, 0))


def bump_usage(user_id: int | str, week: str) -> int:
    data = _load()
    profile = data.get(str(user_id), {})
    usage = profile.get("usage", {})
    usage[week] = int(usage.get(week, 0)) + 1
    profile["usage"] = usage
    data[str(user_id)] = profile
    _save(data)
    return usage[week]
