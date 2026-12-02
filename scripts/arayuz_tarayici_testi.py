"""Arayüzün gerçek bir tarayıcıda uçtan uca testi (isteğe bağlı: Playwright gerekir).

    pip install playwright && python -m playwright install chromium
    py -3 scripts/arayuz_tarayici_testi.py [--goruntu klasor]

Sunucuyu boş bir portta kendisi başlatır ve şunları dener: rehber, oynat/duraklat,
adım, araç seçimi, yola tıklayıp kapatma, üzerinde araç olan yolun kilitli olması,
deprem modu, sekmeler, yöntem karşılaştırması, sona git, dokuz hazır senaryo,
optimal/kısmi teslimat/koruma ayarları, yakınlaştırma ve sürükleme, klavye
kısayolları, ipucu, durum indirme ve 1366×768 ekran. Tarayıcı konsolunda tek bir
hata bile olursa test başarısız sayılır.
"""

import argparse
import asyncio
from pathlib import Path
import sys
import threading

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ayros.arayuz import create_server  # noqa: E402
from ayros.console import safe_console  # noqa: E402


def road_point(road):
    return f"""(() => {{ const e = document.querySelector('[data-road="{road}"]'); const p = e.getPointAtLength(e.getTotalLength() / 2);
        const m = e.getScreenCTM(); return [p.x * m.a + m.e, p.y * m.d + m.f]; }})()"""


async def run(url, shots):
    from playwright.async_api import async_playwright
    checks = []

    def ok(name, condition, detail=''):
        checks.append((name, bool(condition), detail))
        print(f'  [{"TAMAM" if condition else "HATA "}] {name}{" — " + str(detail) if detail else ""}')

    async def shot(page, name):
        if shots:
            await page.screenshot(path=str(shots / f'{name}.png'))

    async with async_playwright() as p:
        browser = await p.chromium.launch(args=['--no-sandbox'])
        page = await browser.new_page(viewport={'width': 1440, 'height': 900})
        errors = []
        page.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda e: errors.append(str(e)))
        await page.goto(url)
        await page.wait_for_timeout(900)
        ok('İlk açılışta kullanım rehberi görünür', await page.is_visible('#guide'))
        await shot(page, '01_rehber')
        await page.click('#guideClose')
        await page.click('#playBtn')
        await page.wait_for_timeout(2500)
        await page.click('#playBtn')
        await page.wait_for_timeout(1500)
        ok('Oynat/duraklat simülasyonu ilerletir', await page.evaluate('STATE.snapshot.step') > 0)
        await shot(page, '02_oynatma')
        await page.click('[data-vid="V03"]')
        await page.wait_for_timeout(300)
        ok('Araç seçilince ayrıntı kartı açılır', await page.is_visible('#vdetail .detail'))
        step = await page.evaluate('STATE.snapshot.step')
        await page.click('#stepBtn')
        await page.wait_for_timeout(900)
        ok('Adım düğmesi tek varış ilerletir', await page.evaluate('STATE.snapshot.step') == step + 1)
        road = await page.evaluate("STATE.snapshot.vehicles.find(v => v.id === 'V03').remaining_roads.slice(-2)[0]")
        x, y = await page.evaluate(road_point(road))
        await page.mouse.click(x, y)
        await page.wait_for_timeout(300)
        ok('Yola tıklayınca durum menüsü açılır', await page.is_visible('#pop'))
        opened = await page.evaluate("document.getElementById('pop').dataset.road")
        await page.click('#pop [data-st="closed"]')
        await page.wait_for_timeout(500)
        ok('Menüden yol kapatılır', await page.evaluate(f"STATE.snapshot.roads['{opened}']") == 'closed', opened)
        busy = await page.evaluate('STATE.snapshot.vehicles.find(v => v.edge_id)?.edge_id')
        if busy:
            await page.evaluate(f"openRoadMenu('{busy}', {{clientX: 500, clientY: 400}})")
            ok('Üzerinde araç olan yolun düğmeleri kilitlidir', await page.is_disabled('#pop [data-st="closed"]'), busy)
            await page.keyboard.press('Escape')
        await shot(page, '03_yol_kapatma')
        await page.click('#quakeBtn')
        ok('Deprem modu açılınca yönlendirme görünür', await page.is_visible('#banner'))
        box = await page.locator('#map').bounding_box()
        await page.mouse.click(box['x'] + box['width'] * 0.7, box['y'] + box['height'] * 0.5)
        await page.wait_for_timeout(800)
        quake = await page.evaluate('STATE.earthquakes.at(-1)')
        ok('Haritaya tıklayınca deprem uygulanır', quake and quake['closed'] + quake['damaged'] > 0, quake and f"{quake['closed']} kapalı, {quake['damaged']} hasarlı")
        await shot(page, '04_deprem')
        for tab in ('tasks', 'events'):
            await page.click(f'[data-tab="{tab}"]')
            ok(f'"{tab}" sekmesi açılır ve içerik gösterir', await page.is_visible(f'#pane-{tab}') and
               len(await page.inner_text(f'#pane-{tab}')) > 20)
        await page.click('[data-tab="compare"]')
        await page.click('#cmpBtn')
        await page.wait_for_selector('#cmpOut .r', timeout=60000)
        rows = await page.evaluate("[...document.querySelectorAll('#cmpOut h4')].length")
        ok('Yöntem karşılaştırması beş ölçütü çizer', rows == 5, rows)
        await shot(page, '05_karsilastirma')
        await page.click('#runBtn')
        await page.wait_for_timeout(700)
        ok('Sona git simülasyonu bitirir', await page.evaluate('STATE.snapshot.can_advance') is False)
        keys = await page.evaluate('PRESETS.map(p => p.key)')
        finished = 0
        for key in keys:
            await page.click(f'.sc[data-key="{key}"]')
            await page.wait_for_timeout(400)
            await page.click('#runBtn')
            await page.wait_for_timeout(400)
            finished += await page.evaluate(f"STATE.preset === '{key}' && !STATE.snapshot.can_advance")
        ok('Bütün hazır senaryolar yüklenip sonuna kadar çalışır', finished == len(keys), f'{finished}/{len(keys)}')
        await page.click('.sc[data-key="normal"]')
        await page.wait_for_timeout(400)
        await page.click('#mOptimal')
        await page.wait_for_timeout(500)
        await page.click('#runBtn')
        await page.wait_for_timeout(500)
        ok('Optimal atama 565 koli taşır', await page.evaluate('STATE.snapshot.logistics.delivered') == 565)
        ok('Optimal seçiliyken kısmi teslimat kilitlidir', await page.is_disabled('#partial'))
        await page.click('#mGreedy')
        await page.wait_for_timeout(500)
        await page.click('.switch')
        await page.wait_for_timeout(500)
        await page.evaluate("document.getElementById('ratio').value = '0.5'; document.getElementById('ratio').dispatchEvent(new Event('change'))")
        await page.wait_for_timeout(500)
        await page.click('#runBtn')
        await page.wait_for_timeout(500)
        ok('Kısmi teslimat + koruma 0,5 → 520 koli', await page.evaluate('STATE.snapshot.logistics.delivered') == 520)
        before = await page.evaluate('view.w')
        await page.click('#zin')
        await page.mouse.move(box['x'] + 400, box['y'] + 300)
        await page.mouse.down()
        await page.mouse.move(box['x'] + 300, box['y'] + 250, steps=5)
        await page.mouse.up()
        ok('Yakınlaştırma ve sürükleme görünümü değiştirir', await page.evaluate('view.w') < before)
        await page.keyboard.press('f')
        await page.keyboard.press('s')
        await page.wait_for_timeout(500)
        await page.keyboard.press(' ')
        await page.wait_for_timeout(900)
        ok('Klavye: S baştan, Boşluk bir adım', await page.evaluate('STATE.snapshot.step') == 1)
        vehicle = await page.query_selector('[data-vehicle]')
        vb = await vehicle.bounding_box()
        await page.mouse.move(vb['x'] + vb['width'] / 2, vb['y'] + vb['height'] / 2)
        await page.wait_for_timeout(200)
        ok('Araç üzerine gelince ipucu görünür', await page.is_visible('#tip'))
        async with page.expect_download() as download:
            await page.click('#saveBtn')
        ok('Durum JSON olarak indirilir', (await download.value).suggested_filename.endswith('.json'))
        await page.set_viewport_size({'width': 1366, 'height': 768})
        await page.wait_for_timeout(300)
        ok('1366×768 ekranda harita görünür', (await page.locator('#map').bounding_box())['height'] > 300)
        await shot(page, '06_1366')
        ok('Tarayıcı konsolunda hata yok', not errors, errors[:3])
        await browser.close()
    return checks


def main(argv=None):
    safe_console()
    parser = argparse.ArgumentParser(description='AYROS arayüzü tarayıcı testi')
    parser.add_argument('--goruntu', type=Path, help='Ekran görüntülerinin kaydedileceği klasör')
    args = parser.parse_args(argv)
    try:
        import playwright  # noqa: F401
    except ImportError:
        print('Playwright kurulu değil: pip install playwright && python -m playwright install chromium', file=sys.stderr)
        return 2
    if args.goruntu:
        args.goruntu.mkdir(parents=True, exist_ok=True)
    server = create_server(0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_address[1]}/'
    print(f'AYROS arayüz tarayıcı testi ({url})')
    try:
        checks = asyncio.run(run(url, args.goruntu))
    finally:
        server.shutdown()
        server.server_close()
    failed = [c for c in checks if not c[1]]
    print(f'\nSonuç: {len(checks) - len(failed)}/{len(checks)} kontrol geçti.')
    return 1 if failed else 0


if __name__ == '__main__':
    raise SystemExit(main())
