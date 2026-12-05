"""Optional browser checks against an already running local Streamlit server."""
import argparse
import csv
from pathlib import Path

from playwright.sync_api import sync_playwright, expect


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8501")
    parser.add_argument("--executable")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    with sync_playwright() as driver:
        browser = driver.chromium.launch(executable_path=args.executable, headless=True)
        for width, height in [(1440, 900), (1280, 720), (390, 844)]:
            page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            for slug, title in [("", "USD/IDR Market Overview"), ("government_era", "Periode pemerintahan"),
                                ("data_explorer", "Eksplorasi data"), ("preprocessing_eda", "Preprocessing & EDA"),
                                ("feature_engineering", "Rekayasa fitur"), ("model_evaluation", "Evaluasi model"),
                                ("government_feature_evaluation", "Evaluasi fitur pemerintahan"),
                                ("exchange_rate_forecast", "Prediksi kurs"), ("methodology", "Metodologi")]:
                page.goto(args.url + "/" + slug, wait_until="domcontentloaded")
                expect(page.get_by_role("heading", name=title, level=1)).to_be_visible(timeout=45000)
                expect(page.get_by_text("RupiahLens AI — proyek akademik", exact=False)).to_be_attached(timeout=45000)
                expect(page.get_by_test_id("stException")).to_have_count(0)
                if slug != "methodology":
                    expect(page.locator(".js-plotly-plot").first).to_be_visible(timeout=30000)
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), (slug, width)
                if slug in ("", "model_evaluation", "exchange_rate_forecast"):
                    page.screenshot(path=str(args.output / f"{slug or 'market'}-{width}.png"))
                if slug == "" and width == 1440:
                    page.get_by_text("Lihat dan unduh observasi terpilih").click()
                    with page.expect_download() as download:
                        page.get_by_test_id("stDownloadButton").get_by_role("button").click()
                    assert download.value.suggested_filename == "market_overview.csv"
                    with download.value.path().open(encoding="utf-8-sig", newline="") as exported:
                        rows = list(csv.DictReader(exported))
                    assert rows and float(rows[-1]["JISDOR"]) > 0
                    page.get_by_role("link", name="Prediksi kurs").click()
                    expect(page.get_by_role("heading", name="Prediksi kurs", level=1)).to_be_visible()
                print(width, slug or "market", flush=True)
            assert not errors, errors
            page.close()
        browser.close()


if __name__ == "__main__":
    main()
