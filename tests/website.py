"""Run from the release root with Playwright and Chromium installed."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright,expect
root=Path(__file__).resolve().parents[1]
site=root/'docs/index.html'
with sync_playwright() as tools:
    browser=tools.chromium.launch()
    context=browser.new_context(reduced_motion="reduce")
    for width,height in [(1440,940),(1024,820),(390,844),(320,630)]:
        page=context.new_page()
        page.set_viewport_size(dict(width=width,height=height))
        errors=[]
        requests=[]
        page.on('request', lambda r: requests.append(r.url))
        page.on('pageerror',lambda error:errors.append(error))
        page.goto(os.environ.get("COVE_SITE_URL",site.as_uri()))
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert page.evaluate('[...document.images].every(x => x.naturalWidth>0)')
        assert page.evaluate('[...document.querySelectorAll("#thumbs img")].every(x => x.naturalWidth===240)')
        if width<620:
            assert page.locator('#thumbs button').first.bounding_box()['height']>=24
        assert page.locator('#current').get_attribute("src").endswith("selection.webp")
        assert 'Ctrl+K' in page.locator('main').inner_text()
        assert 'Ctrl+Alt+O' in page.locator('main').inner_text()
        initial=set(requests)
        assert not any(name.endswith('.png') for name in initial),initial
        assert sum(name.endswith('.webp') and '-thumb.' not in name for name in initial)==1,initial
        for link in page.locator('a').all():
            href=link.get_attribute('href')
            if href.startswith('#'): assert page.locator(href).count()==1
            elif href.startswith('https://'):
                assert href.startswith('https://github.com/nipunbatra/cove-live'),href
            else: assert (site.parent/href).is_file(),href
        for name in ('Cove-Live-arm64.iso','Cove-VM-0.17.zip','SHA256SUMS','CoveData.qcow2','CoveData.vdi','packages.tsv'):
            assert page.locator(f'a[href="https://github.com/nipunbatra/cove-live/releases/download/v0.17.0/{name}"]').count()>0,name
        if 'COVE_SITE_SHOTS' in os.environ:
            page.screenshot(path=str(Path(os.environ['COVE_SITE_SHOTS'])/f'site-{width}.png'))
        assert page.locator('#thumbs button').count()==20
        for i,button in enumerate(page.locator('#thumbs button').all()):
            button.click()
            assert page.locator('#thumbs [aria-pressed=true]').count()==1
            assert button.get_attribute('aria-label')=='Show '+button.get_attribute('title')
            alt=page.locator('#current').get_attribute('alt')
            assert len(alt)>12
            expect(page.locator('#large')).to_have_attribute('alt',alt)
            expect(button).to_have_attribute('aria-pressed','true')
            expect(page.locator('#caption')).to_have_text(button.get_attribute('title'))
            page.locator('#current').evaluate('image => image.decode()')
            assert page.locator('#current').evaluate('image => image.naturalWidth===1440')
            original=page.locator('#original').get_attribute('href')
            assert (site.parent/original).is_file(),original
            assert original.removesuffix('.png').split('/')[-1]+'.webp' == page.locator('#current').get_attribute('src').split('/')[-1]
            expect(page.locator('#position')).to_have_text(f'{i+1:02d} / 20')
        page.locator('#next').click()
        expect(page.locator('#caption')).to_have_text('Group selection')
        page.locator('#next').focus()
        page.keyboard.press('ArrowLeft')
        expect(page.locator('#caption')).to_have_text('Notifications')
        page.keyboard.press('ArrowRight')
        expect(page.locator('#caption')).to_have_text('Group selection')
        page.locator('#expand').click()
        expect(page.locator('dialog')).to_be_visible()
        page.keyboard.press('ArrowLeft')
        expect(page.locator('#description')).to_have_text('Notifications')
        page.keyboard.press('ArrowLeft')
        expect(page.locator('#description')).to_have_text('Calendar & Calculator')
        expect(page.locator('#original')).to_have_attribute('href','images/calendar.png')
        page.keyboard.press('ArrowRight')
        page.locator('#forward').click()
        expect(page.locator('#description')).to_have_text('Group selection')
        page.keyboard.press('Escape')
        expect(page.locator('dialog')).not_to_be_visible()
        expect(page.locator('#expand')).to_be_focused()
        page.locator('[data-slide=workflow]').click()
        expect(page.locator('#description')).to_have_text('Text Editor & Terminal')
        page.locator('#close').click()
        for key,title in [('overview','Workspace Overview'),('commands','Command palette'),('picker','Copy to folder')]:
            page.locator(f'[data-slide={key}]').click()
            expect(page.locator('#description')).to_have_text(title)
            page.keyboard.press('Escape')
        page.locator('summary').first.click()
        expect(page.locator('details[open]')).to_have_count(1)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert not errors,errors
        print('PASS',width)
        page.close()
    browser.close()
