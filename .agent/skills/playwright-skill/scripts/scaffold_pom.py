#!/usr/bin/env python3
"""
Générateur de structure Page Object Model (POM) Playwright (TypeScript ou Python).
Crée pages/, fixtures/, tests/ et la configuration de base sans écraser l'existant.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

TS_FILES: dict[str, str] = {
    "playwright.config.ts": """import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './tests',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  reporter: [['html', { open: 'never' }], ['list']],
  use: {
    baseURL: process.env.BASE_URL ?? 'http://localhost:3000',
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
  },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
  ],
});
""",
    "pages/base.page.ts": """import { Page, expect } from '@playwright/test';

export abstract class BasePage {
  constructor(protected readonly page: Page) {}

  async goto(path: string): Promise<void> {
    await this.page.goto(path);
  }

  async expectToast(message: string): Promise<void> {
    await expect(this.page.getByRole('status')).toContainText(message);
  }
}
""",
    "pages/login.page.ts": """import { Locator, Page, expect } from '@playwright/test';
import { BasePage } from './base.page';

export class LoginPage extends BasePage {
  readonly emailInput: Locator;
  readonly passwordInput: Locator;
  readonly submitButton: Locator;

  constructor(page: Page) {
    super(page);
    this.emailInput = page.getByLabel('Email');
    this.passwordInput = page.getByLabel('Mot de passe');
    this.submitButton = page.getByRole('button', { name: /connexion|se connecter/i });
  }

  async signIn(email: string, password: string): Promise<void> {
    await this.goto('/login');
    await this.emailInput.fill(email);
    await this.passwordInput.fill(password);
    await this.submitButton.click();
  }

  async expectInvalidCredentials(): Promise<void> {
    await expect(this.page.getByRole('alert')).toBeVisible();
  }
}
""",
    "fixtures/test-fixtures.ts": """import { test as base } from '@playwright/test';
import { LoginPage } from '../pages/login.page';

type PagesFixture = {
  loginPage: LoginPage;
};

export const test = base.extend<PagesFixture>({
  loginPage: async ({ page }, use) => {
    await use(new LoginPage(page));
  },
});

export { expect } from '@playwright/test';
""",
    "tests/auth.spec.ts": """import { test, expect } from '../fixtures/test-fixtures';

test.describe('Authentification', () => {
  test('affiche une alerte avec des identifiants invalides', async ({ loginPage, page }) => {
    await loginPage.signIn('wrong@example.com', 'InvalidPass123!');
    await loginPage.expectInvalidCredentials();
    await expect(page).toHaveURL(/\\/login/);
  });
});
""",
}

PY_FILES: dict[str, str] = {
    "pytest.ini": """[pytest]
testpaths = tests
addopts = --screenshot=only-on-failure --tracing=retain-on-failure
""",
    "pages/__init__.py": "",
    "pages/base_page.py": """from playwright.sync_api import Page, expect


class BasePage:
    def __init__(self, page: Page, base_url: str = "http://localhost:8000") -> None:
        self.page = page
        self.base_url = base_url.rstrip("/")

    def goto(self, path: str) -> None:
        self.page.goto(f"{self.base_url}{path}")

    def expect_toast(self, message: str) -> None:
        expect(self.page.get_by_role("status")).to_contain_text(message)
""",
    "pages/login_page.py": """import re
from playwright.sync_api import Page, expect
from .base_page import BasePage


class LoginPage(BasePage):
    def __init__(self, page: Page, base_url: str = "http://localhost:8000") -> None:
        super().__init__(page, base_url)
        self.email_input = page.get_by_label("Email")
        self.password_input = page.get_by_label("Mot de passe")
        self.submit_button = page.get_by_role("button", name=re.compile(r"connexion|se connecter", re.I))

    def sign_in(self, email: str, password: str) -> None:
        self.goto("/login")
        self.email_input.fill(email)
        self.password_input.fill(password)
        self.submit_button.click()

    def expect_invalid_credentials(self) -> None:
        expect(self.page.get_by_role("alert")).to_be_visible()
""",
    "conftest.py": """import os
import pytest
from playwright.sync_api import Page
from pages.login_page import LoginPage


@pytest.fixture
def base_url() -> str:
    return os.getenv("BASE_URL", "http://localhost:8000")


@pytest.fixture
def login_page(page: Page, base_url: str) -> LoginPage:
    return LoginPage(page, base_url)
""",
    "tests/test_auth.py": """import re
from playwright.sync_api import Page, expect
from pages.login_page import LoginPage


def test_invalid_login_shows_alert(login_page: LoginPage, page: Page) -> None:
    login_page.sign_in("wrong@example.com", "InvalidPass123!")
    login_page.expect_invalid_credentials()
    expect(page).to_have_url(re.compile(r"/login"))
""",
}


def scaffold(target: Path, lang: str, force: bool) -> list[str]:
    """Crée les fichiers POM dans le dossier cible et retourne la liste écrite."""
    templates = TS_FILES if lang == "ts" else PY_FILES
    written: list[str] = []

    for rel, content in templates.items():
        dest = target / rel
        if dest.exists() and not force:
            print(f"[SKIP] Déjà existant : {dest}")
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content, encoding="utf-8")
        written.append(str(dest))
        print(f"[OK] Créé : {dest}")
    return written


def main() -> int:
    parser = argparse.ArgumentParser(description="Générateur de structure POM Playwright")
    parser.add_argument("target", nargs="?", default="./e2e", help="Dossier cible (ex: ./e2e)")
    parser.add_argument("--lang", choices=("ts", "py"), default="ts", help="Langage cible (ts ou py)")
    parser.add_argument("--force", action="store_true", help="Écrase les fichiers existants")
    args = parser.parse_args()

    target = Path(args.target).resolve()
    created = scaffold(target, args.lang, args.force)
    print(f"\nTerminé : {len(created)} fichier(s) généré(s) dans {target} (lang={args.lang}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
