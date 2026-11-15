# Templates Playwright Pro Max — POM, Auth `storageState`, Mocking & A11y

## 1. Auth Réutilisable (`tests/auth.setup.ts`)

```typescript
import { test as setup, expect } from '@playwright/test';

const AUTH_FILE = 'playwright/.auth/user.json';

setup('authentification utilisateur standard', async ({ page }) => {
  await page.goto('/login');
  await page.getByLabel('Email').fill(process.env.E2E_USER_EMAIL!);
  await page.getByLabel('Mot de passe').fill(process.env.E2E_USER_PASSWORD!);
  await page.getByRole('button', { name: 'Se connecter' }).click();

  await expect(page).toHaveURL(/\/dashboard/);
  await page.context().storageState({ path: AUTH_FILE });
});
```

Dans `playwright.config.ts` :
```typescript
projects: [
  { name: 'setup', testMatch: /.*\.setup\.ts/ },
  {
    name: 'chromium',
    use: { ...devices['Desktop Chrome'], storageState: 'playwright/.auth/user.json' },
    dependencies: ['setup'],
  },
],
```

---

## 2. Attente Réseau & Mocking d'Erreur (`page.route`)

```typescript
test('affiche une erreur claire si le paiement échoue (500)', async ({ page, checkoutPage }) => {
  await page.route('**/api/checkout', async (route) => {
    await route.fulfill({
      status: 500,
      contentType: 'application/json',
      body: JSON.stringify({ detail: 'Prestataire indisponible' }),
    });
  });

  await checkoutPage.submitOrder();
  await expect(page.getByRole('alert')).toContainText('Prestataire indisponible');
});
```

---

## 3. Audit Accessibilité Automatisé (`@axe-core/playwright`)

```typescript
import AxeBuilder from '@axe-core/playwright';
import { test, expect } from '../fixtures/test-fixtures';

test('le tableau de bord respecte WCAG 2.1 AA', async ({ page }) => {
  await page.goto('/dashboard');
  const results = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21aa'])
    .analyze();

  expect(results.violations).toEqual([]);
});
```

---

## 4. Régression Multi-Viewports & Quarantaine Anti-Flaky (ECC v2)

```typescript
const VIEWPORTS = [
  { name: 'mobile', width: 375, height: 812 },
  { name: 'tablet', width: 768, height: 1024 },
  { name: 'desktop', width: 1440, height: 900 },
] as const;

for (const vp of VIEWPORTS) {
  test(`aucun débordement horizontal sur ${vp.name}`, async ({ page }) => {
    await page.setViewportSize({ width: vp.width, height: vp.height });
    await page.goto('/');
    const hasHorizontalOverflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth
    );
    expect(hasHorizontalOverflow).toBe(false);
  });
}

// Quarantaine explicite en attendant la correction d'un service tiers :
test.fixme('synchronisation webhook Stripe', async ({ page }) => {
  // Flaky: webhook sandbox lent -> suivi dans ticket #123
});
```

Commande diagnostic : `npx playwright test tests/checkout.spec.ts --repeat-each=10 --retries=0`
