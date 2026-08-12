#!/usr/bin/env python3
"""
app.py — Login automation helper for two portals.

The GeM flow captures the CAPTCHA image and runs OCR for testing/inspection.
The CAPTCHA remains a manual step.
"""

from __future__ import annotations

import argparse
import logging
import os
import sys

from dotenv import load_dotenv
from playwright.sync_api import (
    Page,
    TimeoutError as PlaywrightTimeoutError,
    sync_playwright,
)

from extraction import extract_text_from_image


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

log = logging.getLogger("app")


def mask(value: str | None, keep: int = 2) -> str:
    """Return a masked version of a secret for safe logging."""
    if not value:
        return "<empty>"

    if len(value) <= keep:
        return "*" * len(value)

    return value[:keep] + "*" * (len(value) - keep)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Login automation helper for GeM and GRA portals."
    )

    parser.add_argument(
        "--headless",
        action="store_true",
        default=False,
        help="Run the browser headless. Default is headed.",
    )

    parser.add_argument(
        "--gem",
        action="store_true",
        help="Run the assisted GeM login flow.",
    )

    parser.add_argument(
        "--gra",
        action="store_true",
        help="Run the fully automated GRA/VA login flow.",
    )

    args = parser.parse_args()

    if not args.gem and not args.gra:
        parser.error("Specify at least one of --gem or --gra.")

    if args.gem and args.gra:
        parser.error("Specify only one of --gem or --gra per run.")

    return args


def load_config() -> dict:
    load_dotenv()

    required = [
        "GEM_LOGIN_URL",
        "GEM_USER_ID",
        "GRA_LOGIN_URL",
        "GRA_USERNAME",
        "GRA_PASSWORD",
    ]

    values = {name: os.getenv(name) for name in required}

    missing = [name for name, value in values.items() if not value]

    if missing:
        log.error(
            "Missing required .env values: %s",
            ", ".join(missing),
        )
        raise SystemExit(
            "Missing required environment variables: "
            + ", ".join(missing)
            + ". Copy .env.example to .env and fill them in."
        )

    return {
        "gem_login_url": values["GEM_LOGIN_URL"],
        "gem_user_id": values["GEM_USER_ID"],
        "gra_login_url": values["GRA_LOGIN_URL"],
        "gra_username": values["GRA_USERNAME"],
        "gra_password": values["GRA_PASSWORD"],
    }


def download_element_image(
    page: Page,
    element_id: str,
    output_path: str,
) -> bool:
    """Save an element screenshot to output_path."""

    try:
        locator = page.locator(f"#{element_id}")

        locator.wait_for(
            state="visible",
            timeout=10000,
        )

        locator.screenshot(path=output_path)

        log.info(
            "Saved image (id=%s) to %s",
            element_id,
            output_path,
        )

        return True

    except PlaywrightTimeoutError:
        log.error(
            "Could not find/screenshot element with id=%s",
            element_id,
        )
        return False


def pause_for_inspection(
    config: dict,
    message: str,
) -> None:
    """Keep headed browser open until Enter is pressed."""

    if not config.get("_headless"):
        log.info(message)

        try:
            input()
        except (EOFError, KeyboardInterrupt):
            pass

    else:
        log.warning(
            "Running headless — no visible window to inspect."
        )


def run_gem_assisted_flow(
    page: Page,
    config: dict,
) -> None:
    """
    GeM assisted flow:

    1. Open GeM login page.
    2. Fill User ID.
    3. Capture CAPTCHA image.
    4. Run OCR and store the result in extracted_text.
    5. The CAPTCHA itself remains a manual step.
    """

    user_id = config["gem_user_id"]

    log.info("Navigating to GeM login page...")

    page.goto(
        config["gem_login_url"],
        wait_until="domcontentloaded",
    )

    log.info(
        "Typing User ID field (value masked: %s)",
        mask(user_id),
    )

    try:
        user_id_field = page.get_by_label(
            "GeM User Id",
            exact=False,
        )

        if user_id_field.count() == 0:
            user_id_field = page.locator(
                "input[type='text']"
            ).first

        field = user_id_field.first

        field.click()
        field.type(
            user_id or "",
            delay=120,
        )

    except PlaywrightTimeoutError:
        log.error(
            "Could not locate the User ID field."
        )
        raise

    captcha_path = os.path.join(
        os.getcwd(),
        "captcha.png",
    )

    if download_element_image(
        page,
        "captcha1",
        captcha_path,
    ):

        # Run OCR and store the result.
        extracted_text = extract_text_from_image(
            captcha_path
        )

        log.info(
            "OCR result: %s",
            extracted_text,
        )

        math_field = page.locator("#captcha_math")
        math_field.wait_for(state="visible", timeout=10000)
        math_field.fill(extracted_text)

        log.info("Submitting login form...")

        submit_button = page.locator(
            "button[type='submit'], input[type='submit']"
        ).first

        submit_button.wait_for(
            state="visible",
            timeout=10000,
        )

        submit_button.scroll_into_view_if_needed()
        submit_button.click(force=True)

        try:
            page.wait_for_load_state(
                "networkidle",
                timeout=15000,
            )
        except PlaywrightTimeoutError:
            log.warning("Timed out waiting for page to settle.")

        log.info("Current URL after submit: %s", page.url)

    # Stay on whatever page we land on (success or failure) and keep
    # the browser open until the user is done inspecting it.
    pause_for_inspection(
        config,
        "Browser left open so you can see the result. "
        "Press Enter to close.",
    )


def run_gra_automated_flow(
    page: Page,
    config: dict,
) -> None:
    """Fully automated GRA/VA login flow."""

    username = config["gra_username"]
    password = config["gra_password"]

    log.info("Navigating to GRA/VA login page...")

    page.goto(
        config["gra_login_url"],
        wait_until="domcontentloaded",
    )

    log.info(
        "Typing username field (value masked: %s)",
        mask(username),
    )

    username_field = page.get_by_label(
        "Username",
        exact=False,
    )

    if username_field.count() == 0:
        username_field = page.locator(
            "input[type='text'], input[name*='user' i]"
        ).first

    username_field.first.click()
    username_field.first.type(
        username,
        delay=120,
    )

    log.info("Typing password field.")

    password_field = page.get_by_label(
        "Password",
        exact=False,
    )

    if password_field.count() == 0:
        password_field = page.locator(
            "input[type='password']"
        ).first

    password_field.first.click()
    password_field.first.type(
        password,
        delay=120,
    )

    log.info("Submitting login form...")

    submit_button = page.get_by_role(
        "button",
        name="Login",
        exact=False,
    )

    if submit_button.count() == 0:
        submit_button = page.get_by_role(
            "button",
            name="Submit",
            exact=False,
        )

    submit_button.first.click()

    try:
        page.wait_for_load_state(
            "networkidle",
            timeout=15000,
        )
    except PlaywrightTimeoutError:
        log.warning(
            "Timed out waiting for page to settle."
        )

    log.info(
        "GRA login flow complete. Current URL: %s",
        page.url,
    )

    # Stay on whatever page we land on (success or failure) and keep
    # the browser open until the user is done inspecting it.
    pause_for_inspection(
        config,
        "Browser left open so you can see the result. "
        "Press Enter to close.",
    )


def main() -> int:
    args = parse_args()

    config = load_config()
    config["_headless"] = args.headless

    with sync_playwright() as p:

        launch_kwargs = {
            "headless": args.headless
        }

        context_kwargs = {}

        if not args.headless:
            launch_kwargs["slow_mo"] = 250
            launch_kwargs["args"] = [
                "--start-maximized"
            ]

            context_kwargs["no_viewport"] = True

        browser = p.chromium.launch(
            **launch_kwargs
        )

        context = browser.new_context(
            **context_kwargs
        )

        page = context.new_page()

        try:

            if args.gem:
                run_gem_assisted_flow(
                    page,
                    config,
                )

            elif args.gra:
                run_gra_automated_flow(
                    page,
                    config,
                )

        except Exception:
            log.exception("Flow failed.")
            return 1

        finally:
            context.close()
            browser.close()

    return 0


if __name__ == "__main__":
    sys.exit(main())
