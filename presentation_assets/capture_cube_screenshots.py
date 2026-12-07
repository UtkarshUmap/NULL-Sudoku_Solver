"""Capture real Cube Lab UI states for the project presentation and report."""

from pathlib import Path
import time

from selenium import webdriver
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.support.ui import Select, WebDriverWait

ROOT = Path(__file__).resolve().parents[1]
ASSETS = Path(__file__).resolve().parent
URL = "http://127.0.0.1:5055/cube"


def main() -> None:
    options = Options()
    options.binary_location = "/snap/firefox/current/usr/lib/firefox/firefox"
    options.add_argument("-headless")
    driver = webdriver.Firefox(options=options)
    try:
        driver.set_window_size(1600, 1100)
        driver.get(URL)
        wait = WebDriverWait(driver, 30)
        wait.until(lambda browser: browser.find_element("id", "renderer-badge").text in {"WEBGL 3D", "CANVAS 3D", "FLAT 2D ONLY"})
        wait.until(lambda browser: "649 / 729" in browser.find_element("id", "cell-count").text)
        driver.save_screenshot(str(ASSETS / "cube_lab_overview.png"))

        driver.find_element("css selector", '[data-mode="layers"]').click()
        Select(driver.find_element("id", "slice-axis")).select_by_value("x")
        wait.until(lambda browser: browser.find_element("id", "layers-title").text.startswith("All 9 X"))
        driver.find_element("id", "layers-panel").screenshot(str(ASSETS / "cube_lab_all_x_layers.png"))

        driver.find_element("css selector", '[data-mode="flat"]').click()
        Select(driver.find_element("id", "slice-axis")).select_by_value("z")
        wait.until(lambda browser: len(browser.find_elements("css selector", ".flat-cell")) == 81)
        driver.find_elements("css selector", ".flat-cell:not(.given)")[0].click()
        driver.save_screenshot(str(ASSETS / "cube_lab_flat_slice_edit.png"))

        driver.find_element("id", "reset-sample").click()
        Select(driver.find_element("id", "solve-algorithm")).select_by_value("forward_checking")
        driver.find_element("id", "solve-cube").click()
        wait.until(lambda browser: "Forward checking" in browser.find_element("id", "stream-label").text and "UNIQUE" in browser.find_element("id", "stream-label").text)
        driver.save_screenshot(str(ASSETS / "cube_lab_solver_replay.png"))
        driver.find_element("id", "step-end").click()
        driver.save_screenshot(str(ASSETS / "cube_lab_completed_replay.png"))

        driver.find_element("id", "benchmark-suite").click()
        wait.until(lambda browser: "4/4 algorithms" in browser.find_element("id", "comparison-status").text)
        research = driver.find_element("css selector", ".research-card")
        research.screenshot(str(ASSETS / "cube_lab_benchmark_results.png"))
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
