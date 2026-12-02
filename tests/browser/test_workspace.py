import os
import re

from playwright.sync_api import expect


def test_incident_lifecycle(page):
    page.goto("http://127.0.0.1:5173")
    page.get_by_label("Username").fill("demo-admin")
    page.get_by_label("Password").fill(os.environ["BROWSER_ADMIN_PASSWORD"])
    page.get_by_role("button", name="Sign in").click()
    expect(page.get_by_role("heading", name="Incident queue")).to_be_visible()
    page.get_by_label("Title", exact=True).fill("Synthetic suspicious login")
    create_form = page.locator("form").filter(has=page.get_by_role("button", name="Create incident"))
    create_form.locator('select[name="severity"]').select_option("high")
    page.get_by_label("Description").fill("Synthetic browser test fixture")
    page.get_by_role("button", name="Create incident").click()
    expect(page.get_by_role("heading", name=re.compile("Synthetic suspicious login"))).to_be_visible()
    page.get_by_role("button", name="Move to investigating").click()
    expect(page.get_by_role("button", name="Move to resolved")).to_be_visible()
    page.get_by_role("button", name="Move to resolved").click()
    expect(page.get_by_role("button", name="Move to open")).to_be_visible()
    expect(page.locator(".history").get_by_text("status_changed", exact=True)).to_have_count(2)
    if artifact_dir := os.environ.get("BROWSER_ARTIFACT_DIR"):
        page.screenshot(path=os.path.join(artifact_dir, "incident-workspace.png"), full_page=True)
    page.get_by_role("button", name="Sign out").click()
    expect(page.get_by_role("heading", name="Security workspace")).to_be_visible()
    page.get_by_label("Username").fill("demo-viewer")
    page.get_by_label("Password").fill(os.environ["BROWSER_VIEWER_PASSWORD"])
    page.get_by_role("button", name="Sign in").click()
    expect(page.get_by_role("heading", name="Incident queue")).to_be_visible()
    page.get_by_role("button", name=re.compile("Synthetic suspicious login")).click()
    expect(page.get_by_role("heading", name=re.compile("Synthetic suspicious login"))).to_be_visible()
    expect(page.get_by_role("button", name="Create incident")).to_have_count(0)
    expect(page.get_by_role("button", name="Move to open")).to_have_count(0)
    expect(page.get_by_role("button", name="Update assignment")).to_have_count(0)
    page.reload()
    expect(page.get_by_role("heading", name="Security workspace")).to_be_visible()
