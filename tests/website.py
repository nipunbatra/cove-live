"""Run from the release root with Playwright and Chromium installed."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright,expect
root=Path(__file__).resolve().parents[1]
site=root/'docs/index.html'
with sync_playwright() as tools:
    browser=tools.chromium.launch()
    for width,height in [(1440,940),(1024,820),(390,844),(320,630)]:
        page=browser.new_page(viewport=dict(width=width,height=height),reduced_motion='reduce')
        errors=[]
        page.on('pageerror',lambda error:errors.append(error))
        page.goto(os.environ.get("COVE_SITE_URL",site.as_uri()))
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert page.evaluate('[...document.images].every(x => x.naturalWidth>0)')
        for link in page.locator('a').all():
            href=link.get_attribute('href')
            if href.startswith('#'): assert page.locator(href).count()==1
            elif href.startswith('https://'):
                assert href.startswith('https://github.com/nipunbatra/cove-live'),href
            else: assert (site.parent/href).is_file(),href
        for name in ('Cove-Live-arm64.iso','Cove-VM-0.4.zip','SHA256SUMS','CoveData.qcow2','CoveData.vdi','packages.tsv'):
            assert page.locator(f'a[href="https://github.com/nipunbatra/cove-live/releases/download/v0.4.0/{name}"]').count()>0,name
        if 'COVE_SITE_SHOTS' in os.environ:
            page.screenshot(path=str(Path(os.environ['COVE_SITE_SHOTS'])/f'site-{width}.png'))
        assert page.locator('#thumbs button').count()==8
        for i,button in enumerate(page.locator('#thumbs button').all()):
            button.click()
            expect(button).to_have_attribute('aria-pressed','true')
            expect(page.locator('#caption')).to_have_text(button.get_attribute('title'))
            page.wait_for_function('document.getElementById("current").naturalWidth===1440')
        page.locator('#next').click()
        expect(page.locator('#caption')).to_have_text('Desktop')
        page.locator('#expand').click()
        expect(page.locator('dialog')).to_be_visible()
        page.keyboard.press('ArrowLeft')
        expect(page.locator('#description')).to_have_text('Notifications')
        page.locator('#forward').click()
        expect(page.locator('#description')).to_have_text('Desktop')
        page.keyboard.press('Escape')
        expect(page.locator('dialog')).not_to_be_visible()
        page.locator('[data-slide=workflow]').click()
        expect(page.locator('#description')).to_have_text('Text Editor & Terminal')
        page.locator('#close').click()
        page.locator('summary').first.click()
        expect(page.locator('details[open]')).to_have_count(1)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert not errors,errors
        print('PASS',width)
        page.close()
    browser.close()
