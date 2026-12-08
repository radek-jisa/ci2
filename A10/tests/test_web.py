import os
import shutil

import pytest
from playwright.sync_api import Page, expect, sync_playwright

BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:5000")
TEREPHTHALIC_ACID_SMILES = "OC(=O)c1ccc(cc1)C(O)=O"


@pytest.fixture
def page():
    with sync_playwright() as playwright:
        launch_options = {}
        channel = os.getenv("PLAYWRIGHT_CHANNEL", "").strip()
        executable = os.getenv("PLAYWRIGHT_CHROMIUM_EXECUTABLE", "").strip()
        if channel:
            launch_options["channel"] = channel
        elif executable:
            launch_options["executable_path"] = executable
        elif os.name == "nt":
            launch_options["channel"] = "msedge"
        else:
            launch_options["executable_path"] = shutil.which("chromium")

        browser = playwright.chromium.launch(**launch_options)
        yield browser.new_page()
        browser.close()


def test_search_displays_chembl_data_and_rendered_image(page: Page):
    page.set_default_timeout(180_000)
    page.goto(BASE_URL)

    smiles_input = page.get_by_role("textbox", name="SMILES:")
    expect(smiles_input).to_be_visible()
    smiles_input.fill(TEREPHTHALIC_ACID_SMILES)
    expect(smiles_input).to_have_value(TEREPHTHALIC_ACID_SMILES)

    search_button = page.get_by_role("button", name="Search")
    image_responses = []
    page.on(
        "response",
        lambda response: image_responses.append(response)
        if "/static/molecule_" in response.url and response.url.endswith(".png")
        else None,
    )
    with page.expect_response(
        lambda response: response.url.endswith("/api/search")
        and response.request.method == "POST",
        timeout=180_000,
    ) as api_response:
        search_button.click()

    response = api_response.value
    assert response.status == 200, response.text()
    payload = response.json()
    compound = payload["compound"]
    assert compound["id"].startswith("CHEMBL")
    assert compound["formula"] == "C8H6O4"
    assert compound["inchikey"] == "KKEYFWRCBNTPAC-UHFFFAOYSA-N"

    expect(page).to_have_url(f"{BASE_URL}/")
    formula_row = page.get_by_role("row", name="Molecular formula C8H6O4")
    inchikey_row = page.get_by_role(
        "row", name="Standard InChIKey KKEYFWRCBNTPAC-UHFFFAOYSA-N"
    )
    expect(formula_row).to_be_visible()
    expect(inchikey_row).to_be_visible()

    molecule_image = page.locator("img.molecule-image")
    expect(molecule_image).to_be_visible()
    page.wait_for_function(
        "(image) => image.complete && image.naturalWidth > 0",
        arg=molecule_image.element_handle(),
        timeout=180_000,
    )
    assert image_responses, "The browser did not request a generated molecule image."
    rendered = next(
        response for response in image_responses
        if response.request.method == "GET"
    )
    assert rendered.status == 200
    assert rendered.headers.get("content-type", "").startswith("image/png")
    assert rendered.body().startswith(b"\x89PNG\r\n\x1a\n")


def test_invalid_smiles_shows_error_without_navigating(page: Page):
    page.goto(BASE_URL)
    page.get_by_role("textbox", name="SMILES:").fill("not-a-valid-smiles")

    with page.expect_response(
        lambda response: response.url.endswith("/api/search")
        and response.request.method == "POST"
    ) as api_response:
        page.get_by_role("button", name="Search").click()

    assert api_response.value.status == 400
    expect(page).to_have_url(f"{BASE_URL}/")
    expect(page.get_by_role("status")).to_contain_text("Invalid SMILES.")
