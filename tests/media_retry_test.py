"""Browser regression: expired lazy image links renew once, never loop."""
import base64
import unittest
from playwright.async_api import async_playwright, expect

PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII=')

class MediaRetryTests(unittest.IsolatedAsyncioTestCase):
    async def test_expired_links_renew_once(self):
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page(viewport={'width': 1280, 'height': 1800})
            renewals = []
            async def media(route):
                path = route.request.url.split('path=')[-1]
                renewals.append(path)
                await route.fulfill(json={'url': '/security-fresh.png' if path == 'allowed.png' else '/security-failed.png'})
            await page.route('**/api/public/media?*', media)
            await page.route('**/security-expired.png*', lambda route: route.fulfill(status=403, body='Expired'))
            await page.route('**/security-fresh.png', lambda route: route.fulfill(content_type='image/png', body=PNG))
            await page.route('**/security-failed.png', lambda route: route.fulfill(status=403, body='Unavailable'))
            try:
                await page.goto('http://localhost:8080/site/a-lykeiou.html', wait_until='domcontentloaded')
                await expect(page.get_by_role('heading', name='Πρόγραμμα Σπουδών Α΄ Λυκείου', exact=True)).to_be_visible()
                await page.evaluate("import('/site/cms.js')")
                for name, path in [('Renewed permitted image', 'allowed.png'), ('Bounded failed image', 'failed.png')]:
                    await page.evaluate('''({name, path}) => {
                        const image = document.createElement('img');
                        image.alt = name;
                        image.dataset.mediaPath = path;
                        image.dataset.errors = '0';
                        image.addEventListener('error', () => image.dataset.errors = String(Number(image.dataset.errors) + 1));
                        image.loading = 'lazy';
                        image.src = '/security-expired.png?' + path;
                        document.body.prepend(image);
                    }''', {'name': name, 'path': path})
                    img = page.get_by_role('img', name=name, exact=True)
                    if path == 'allowed.png':
                        await expect(img).to_have_attribute('src', '/security-fresh.png')
                        await expect(img).to_have_js_property('complete', True)
                        self.assertGreater(await img.evaluate('(image) => image.naturalWidth'), 0)
                    else:
                        await expect(img).to_have_attribute('data-errors', '2')
                    self.assertEqual(renewals.count(path), 1)
            except Exception:
                print(await page.locator('body').aria_snapshot())
                raise
            finally:
                await browser.close()

if __name__ == '__main__':
    unittest.main()
