"""Веб-беттің нақты скриншоттары (Playwright)."""
import sys

from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080"

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 760})
    pg.goto(BASE + "/")
    pg.wait_for_timeout(800)
    pg.screenshot(path="shots/01-dashboard.png", full_page=True)
    pg.goto(BASE + "/health")
    pg.wait_for_timeout(300)
    pg.screenshot(path="shots/02-health.png", clip={"x": 0, "y": 0, "width": 1280, "height": 140})
    pg.goto(BASE + "/orders/2")
    pg.wait_for_timeout(300)
    pg.screenshot(path="shots/03-order-cost.png", full_page=True)
    b.close()
