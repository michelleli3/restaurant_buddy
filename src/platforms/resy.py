"""
Resy platform: uses Resy's internal REST API (reverse-engineered, widely documented).
No browser needed — pure HTTP.
"""
import os
from datetime import time as dtime

import httpx

from src.models import Slot, Target

_BASE = "https://api.resy.com"
_API_KEY = "VbWk7s3L4KiK5fzlO7JD3Q5EYolJI7n5"  # public Resy web API key

_session_token: str | None = None


def _headers(auth_token: str | None = None) -> dict:
    h = {
        "Authorization": f'ResyAPI api_key="{_API_KEY}"',
        "X-Origin": "https://resy.com",
        "Origin": "https://resy.com",
        "Referer": "https://resy.com/",
    }
    if auth_token:
        h["X-Resy-Auth-Token"] = auth_token
    return h


def login() -> str:
    """Authenticate and return the session token."""
    global _session_token
    if _session_token:
        return _session_token

    email = os.environ["RESY_EMAIL"]
    password = os.environ["RESY_PASSWORD"]

    resp = httpx.post(
        f"{_BASE}/3/auth/password",
        data={"email": email, "password": password},
        headers=_headers(),
    )
    resp.raise_for_status()
    _session_token = resp.json()["token"]
    print("[resy] logged in")
    return _session_token


def find_slots(target: Target, date: str) -> list[Slot]:
    """Return available slots for *target* on *date*."""
    token = login()
    resp = httpx.get(
        f"{_BASE}/4/find",
        params={
            "lat": 0,
            "long": 0,
            "day": date,
            "party_size": target.party_size,
            "venue_id": target.venue_id,
        },
        headers=_headers(token),
    )
    if resp.status_code == 404:
        return []
    resp.raise_for_status()

    slots: list[Slot] = []
    results = resp.json().get("results", {}).get("venues", [])
    for venue in results:
        for slot_data in venue.get("slots", []):
            date_str = slot_data["date"]["start"]  # e.g. "2026-06-20 19:00:00"
            slot_time = dtime.fromisoformat(date_str.split(" ")[1][:5])
            if not (target.earliest_time <= slot_time <= target.latest_time):
                continue
            config = slot_data.get("config", {})
            seat_type = config.get("type", "")
            if target.seat_type and seat_type != target.seat_type:
                continue
            slots.append(Slot(
                date=date,
                time=slot_time,
                token=slot_data["config"]["token"],
                seat_type=seat_type,
            ))
    return slots


def book(target: Target, slot: Slot) -> bool:
    """Book *slot* for *target*. Returns True on success."""
    token = login()

    # Step 1: get booking details / payment token
    detail_resp = httpx.post(
        f"{_BASE}/3/details",
        json={
            "commit": 1,
            "config_id": slot.token,
            "day": slot.date,
            "party_size": target.party_size,
        },
        headers=_headers(token),
    )
    detail_resp.raise_for_status()
    book_token = detail_resp.json()["book_token"]["value"]

    # Step 2: confirm booking
    book_resp = httpx.post(
        f"{_BASE}/3/book",
        json={
            "book_token": book_token,
            "source_id": "resy.com-venue-details",
        },
        headers=_headers(token),
    )
    book_resp.raise_for_status()
    res_id = book_resp.json().get("resy_token")
    print(f"[resy] booked! reservation token: {res_id}")
    return True
