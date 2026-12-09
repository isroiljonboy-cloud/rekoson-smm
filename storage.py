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


# ---------------------------------------------------------------------------
# Haftalik reja tasdiqlash (approval batch)
# ---------------------------------------------------------------------------
def get_approved(user_id: int | str, week: str) -> list:
    """Tasdiqlangan kunlar indekslari (0–4)."""
    profile = get_profile(user_id)
    approved = profile.get("approvals", {}).get(week, [])
    return [int(i) for i in approved if 0 <= int(i) <= 4]


def approve_day(user_id: int | str, week: str, idx: int) -> list:
    """Kunni tasdiqlangan deb belgilash; yangilangan ro'yxatni qaytaradi."""
    data = _load()
    profile = data.get(str(user_id), {})
    approvals = profile.get("approvals", {})
    week_list = [int(i) for i in approvals.get(week, [])]
    if 0 <= idx <= 4 and idx not in week_list:
        week_list.append(idx)
    approvals[week] = sorted(week_list)
    profile["approvals"] = approvals
    data[str(user_id)] = profile
    _save(data)
    return approvals[week]


def get_plan_override(user_id: int | str, week: str, idx: int) -> str:
    profile = get_profile(user_id)
    overrides = profile.get("plan_overrides", {}).get(week, {})
    return str(overrides.get(str(idx), ""))


def set_plan_override(user_id: int | str, week: str, idx: int, text: str) -> None:
    """Kun matnini foydalanuvchi tahriri bilan almashtirish."""
    data = _load()
    profile = data.get(str(user_id), {})
    overrides = profile.get("plan_overrides", {})
    week_overrides = dict(overrides.get(week, {}))
    week_overrides[str(idx)] = text
    overrides[week] = week_overrides
    profile["plan_overrides"] = overrides
    data[str(user_id)] = profile
    _save(data)
