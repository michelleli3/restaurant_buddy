"""
OpenTable platform: uses Playwright to drive the browser, since OpenTable
does not expose a public API.
"""
import os
from datetime import time as dtime

from playwright.sync_api import sync_playwright, Page

from src.models import Slot, Target

_OT_BASE = "https://www.opentable.com"


def _login(page: Page) -> None:
    page.goto(f"{_OT_BASE}/login")
    page.fill('input[name="email"]', os.environ["OPENTABLE_EMAIL"])
    page.fill('input[name="password"]', os.environ["OPENTABLE_PASSWORD"])
    page.click('button[type="submit"]')
    page.wait_for_url(f"{_OT_BASE}/**", timeout=15_000)
    print("[opentable] logged in")


def find_slots(target: Target, date: str) -> list[Slot]:
    """Return available slots for *target* on *date* (headless browser)."""
    slots: list[Slot] = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        ctx = browser.new_context()
        page = ctx.new_page()

        _login(page)

        # Navigate to the restaurant availability page
        url = (
            f"{_OT_BASE}/restaurant/profile/{target.venue_id}/reserve"
            f"?covers={target.party_size}&dateTime={date}T{target.earliest_time.strftime('%H:%M')}"
        )
        page.goto(url)
        page.wait_for_load_state("networkidle", timeout=20_000)

        # Scrape time slot buttons
        time_buttons = page.query_selector_all('[data-test="time-button"]')
        for btn in time_buttons:
            label = btn.inner_text().strip()  # e.g. "7:00 PM"
            try:
                slot_time = dtime.strptime(label, "%I:%M %p").replace(second=0, microsecond=0)
            except ValueError:
                continue
            if not (target.earliest_time <= slot_time <= target.latest_time):
                continue
            token = btn.get_attribute("data-availability-id") or label
            slots.append(Slot(date=date, time=slot_time, token=token))

        browser.close()

    return slots


def book(target: Target, slot: Slot) -> bool:
    """Complete the booking flow for *slot* via the browser."""
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=False)  # visible so you can solve any CAPTCHA
        ctx = browser.new_context()
        page = ctx.new_page()

        _login(page)

        url = (
            f"{_OT_BASE}/restaurant/profile/{target.venue_id}/reserve"
            f"?covers={target.party_size}&dateTime={slot.date}T{slot.time.strftime('%H:%M')}"
        )
        page.goto(url)
        page.wait_for_load_state("networkidle", timeout=20_000)

        # Click the matching time button
        btn = page.query_selector(f'[data-availability-id="{slot.token}"]')
        if not btn:
            print(f"[opentable] slot {slot.time} disappeared before booking")
            browser.close()
            return False

        btn.click()
        page.wait_for_load_state("networkidle", timeout=15_000)

        # Confirm page — click the final "Complete reservation" button
        confirm = page.query_selector('[data-test="complete-reservation-button"]')
        if confirm:
            confirm.click()
            page.wait_for_load_state("networkidle", timeout=15_000)
            print("[opentable] reservation confirmed!")
            browser.close()
            return True

        print("[opentable] could not find confirmation button — manual intervention needed")
        browser.close()
        return False
