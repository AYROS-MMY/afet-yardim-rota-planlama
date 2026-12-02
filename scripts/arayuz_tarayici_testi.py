"""Arayüzün gerçek bir tarayıcıda uçtan uca testi (isteğe bağlı: Playwright gerekir).

    pip install playwright && python -m playwright install chromium
    py -3 scripts/arayuz_tarayici_testi.py [--goruntu klasor]

Sunucuyu boş bir portta kendisi başlatır ve şunları dener: rehber, oynat/duraklat,
adım, araç seçimi, yola tıklayıp kapatma, üzerinde araç olan yolun kilitli olması,
deprem modu, sekmeler, yöntem karşılaştırması, sona git, bütün hazır senaryolar,
optimal/kısmi teslimat/koruma ayarları, yakınlaştırma ve sürükleme, klavye
kısayolları, ipucu, durum indirme, 1366×768 ekran; ayrıca varsayılan eğitim
haritası, “şu an ne oluyor” anlatımı, sözlük, yer adları, dört harita stili ve
yangın/sel/heyelan araçları; hızlı tıklama stres testi, tam ekran modu ve
“Kendi senaryonu kur” editörü. Tarayıcı konsolunda tek bir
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


def node_point(node):
    return f"""(() => {{ const n = nodeIdx['{node}'], p = proj([n.x, n.y]), m = document.getElementById('map').getScreenCTM();
        return [p[0] * m.a + m.e, p[1] * m.d + m.f]; }})()"""


OPEN_GROUPS = "document.querySelectorAll('details.grp').forEach(d => d.open = true)"


async def pick(page, key):
    await page.evaluate(OPEN_GROUPS)
    await page.click(f'.sc[data-key="{key}"]')
    await page.wait_for_timeout(450)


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
        ok('Varsayılan senaryo eğitim kasabasıdır', await page.evaluate('STATE.preset') == 'egitim')
        ok('Anlatım kutusu planı düz cümleyle anlatır', 'Plan hazır' in await page.inner_text('#story'))
        ok('Küçük haritada yer adları yazılıdır', 'Pazar yeri' in await page.evaluate("document.getElementById('map').textContent"))
        ok('Senaryolar gruplanmıştır', await page.evaluate("document.querySelectorAll('details.grp').length") >= 4)
        await page.click('.qm[data-term="koruma"]')
        await page.wait_for_timeout(250)
        hl = await page.evaluate("document.querySelector('#glossList .hl')?.dataset.term")
        ok('“?” düğmesi sözlükte ilgili terimi açar', await page.is_visible('#glossary') and hl == 'koruma', hl)
        await shot(page, '01b_sozluk')
        await page.keyboard.press('Escape')
        ok('Sözlük Esc ile kapanır', not await page.is_visible('#glossary'))
        await pick(page, 'normal')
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
            await pick(page, key)
            await page.click('#runBtn')
            await page.wait_for_timeout(400)
            finished += await page.evaluate(f"STATE.preset === '{key}' && !STATE.snapshot.can_advance")
        ok('Bütün hazır senaryolar yüklenip sonuna kadar çalışır', finished == len(keys), f'{finished}/{len(keys)}')
        await pick(page, 'normal')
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
        ok('Koruma ayarı örnekle açıklanır', '100 koliluk' in await page.inner_text('#ratioHint'))
        ok('Bitince anlatım kutusu özet verir', 'Simülasyon bitti' in await page.inner_text('#story'))
        before = await page.evaluate('view.w')
        await page.click('#zin')
        await page.mouse.move(box['x'] + 400, box['y'] + 300)
        await page.mouse.down()
        await page.mouse.move(box['x'] + 300, box['y'] + 250, steps=5)
        await page.mouse.up()
        ok('Yakınlaştırma ve sürükleme görünümü değiştirir', await page.evaluate('view.w') < before)
        await page.keyboard.press('0')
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
        await page.set_viewport_size({'width': 1440, 'height': 900})
        # Afet araçları
        await pick(page, 'egitim_yangin')
        radii = []
        for _ in range(4):
            await page.click('#stepBtn')
            await page.wait_for_timeout(900)
            radii.append(await page.evaluate("(STATE.hazards.find(h => h.kind === 'yangin') || {}).radius_km || 0"))
        ok('Zamanlanmış yangın çıkar ve her adımda büyür', radii[-1] > radii[1] > 0, radii)
        await shot(page, '07_yangin')
        await pick(page, 'egitim')
        await page.click('#fireBtn')
        ok('Yangın aracı seçilince yönlendirme görünür', 'Yangın' in await page.inner_text('#banner'))
        x, y = await page.evaluate(node_point('K7'))
        await page.mouse.click(x, y)
        await page.wait_for_timeout(600)
        fire = await page.evaluate("STATE.hazards.at(-1)")
        ok('Haritaya tıklayınca yangın başlar ve yol kapatır', fire and fire['kind'] == 'yangin' and fire['closed'] > 0, fire and fire['closed'])
        await page.click('#slideBtn')
        x, y = await page.evaluate(node_point('A4'))
        await page.mouse.click(x, y)
        await page.wait_for_timeout(600)
        slide = await page.evaluate("STATE.hazards.at(-1)")
        ok('Heyelan seçilen yerin çevresindeki yolları kapatır', slide['kind'] == 'heyelan' and slide['closed'] > 0, slide['closed'])
        await page.click('#runBtn')
        await page.wait_for_timeout(600)
        ok('Afetlerden sonra simülasyon tutarlı biter', await page.evaluate(
            'STATE.snapshot.logistics.delivered <= STATE.snapshot.logistics.requested && !STATE.snapshot.can_advance'))
        await shot(page, '08_yangin_heyelan')
        await pick(page, 'sehir')
        ok('Nehirsiz haritada sel düğmesi kilitlidir', await page.is_disabled('#floodBtn'))
        await pick(page, 'delta')
        await page.click('#floodBtn')
        await page.evaluate("document.getElementById('flevel').value = '0.9'; floodText()")
        ok('Sel seviyesi açıklaması köprüleri anlatır', 'kapanır' in await page.inner_text('#flHint'))
        await page.click('#floodGo')
        await page.wait_for_timeout(600)
        flood = await page.evaluate("STATE.hazards.at(-1)")
        bridges = await page.evaluate("MAP.roads.filter(r => r.type === 'bridge').every(r => STATE.snapshot.roads[r.id] === 'closed')")
        ok('Sel %90: bütün köprüler kapanır', flood['kind'] == 'sel' and bridges, flood['closed'])
        await page.click('[data-tab="compare"]')
        await page.click('#cmpBtn')
        await page.wait_for_selector('#cmpOut .r', timeout=60000)
        ok('Karşılaştırma afet sonrası da çalışır', await page.evaluate("document.querySelectorAll('#cmpOut .r').length") == 20)
        await shot(page, '09_sel')
        backgrounds = set()
        for name in ('acik', 'arazi', 'gece', 'kontrast'):
            await page.evaluate(f"theme = '{name}'; drawMap()")
            backgrounds.add(await page.evaluate("document.getElementById('map').style.background"))
            await shot(page, f'10_stil_{name}')
        ok('Dört harita stili farklı görünür', len(backgrounds) == 4, len(backgrounds))
        await page.evaluate("theme = 'acik'; drawMap()")
        await page.click('#styleBtn')
        ok('Stil düğmesi stili değiştirir', await page.evaluate('theme') == 'arazi')
        await page.click('#namesBtn')
        ok('Yer adları gizlenebilir', 'Liman mahallesi' not in await page.evaluate("document.getElementById('map').textContent"))
        await page.click('#namesBtn')
        ok('Yer adları yeniden gösterilir', 'Liman mahallesi' in await page.evaluate("document.getElementById('map').textContent"))
        # Hızlı tıklama stres testi: senaryo değiştir + oynat, 4× hızda, art arda
        await page.evaluate(OPEN_GROUPS)
        await page.click('[data-sp="4"]')
        for _ in range(3):
            for key in ('egitim', 'dag', 'sehir', 'delta_sel', 'egitim_yangin', 'normal'):
                await page.click(f'.sc[data-key="{key}"]', no_wait_after=True)
                await page.wait_for_timeout(25)
                await page.click('#playBtn', no_wait_after=True)
                await page.keyboard.press(' ')
                await page.wait_for_timeout(90)
        await page.wait_for_timeout(1500)
        await pick(page, 'dag')
        await page.click('#playBtn')
        await page.wait_for_timeout(2500)
        server = await page.evaluate("fetch('/api/state').then(r => r.json()).then(s => s.snapshot.step)")
        client = await page.evaluate('STATE.snapshot.step')
        ok('Hızlı senaryo değiştirip oynatınca takılmaz', client > 0 and await page.evaluate('MAP.nodes.length') == 12,
           f'adım {client}')
        await page.evaluate("if (playing) document.getElementById('playBtn').click()")
        await page.wait_for_timeout(1600)
        server = await page.evaluate("fetch('/api/state').then(r => r.json()).then(s => s.snapshot.step)")
        ok('Ekrandaki durum sunucuyla aynı', await page.evaluate('STATE.snapshot.step') == server and
           not await page.evaluate('busy'), server)
        await page.click('[data-sp="1"]')
        # Tam ekran (odak) modu
        await page.keyboard.press('f')
        await page.wait_for_timeout(400)
        focus = await page.evaluate("document.body.classList.contains('focus')")
        side = await page.is_visible('aside.side')
        mapbox = await page.locator('#map').bounding_box()
        ok('F tuşu tam ekran modunu açar, sol panel gizlenir, harita büyür', focus and not side and mapbox['width'] > 900,
           int(mapbox['width']))
        ok('Tam ekranda göstergeler, oynatma ve sağ panel durur', await page.is_visible('#kpis') and
           await page.is_visible('#playBtn') and await page.is_visible('#pane-vehicles') or await page.is_visible('.tabs'))
        await shot(page, '11_tam_ekran')
        await page.keyboard.press('f')
        await page.wait_for_timeout(300)
        ok('F tuşu tam ekrandan çıkar', not await page.evaluate("document.body.classList.contains('focus')"))
        # Kendi senaryonu kur
        await page.evaluate("localStorage.removeItem('ayros_ozel'); ed = null")
        await page.click('#newScen')
        await page.wait_for_timeout(300)
        ok('Editör boş haritayla açılır, başlat kilitlidir', await page.is_visible('#editor') and
           await page.is_disabled('#edStart') and await page.evaluate('ed.nodes.length') == 0)
        await shot(page, '12_editor_bos')

        async def at(x, y):
            return await page.evaluate(f"""(() => {{ const p = proj([{x}, {y}]), m = document.getElementById('map').getScreenCTM();
                return [p[0] * m.a + m.e, p[1] * m.d + m.f]; }})()""")
        await page.mouse.click(*(await at(1, 1)))                     # depo (içinde 1 lojistik aracı)
        await page.click('[data-et="area"]')
        await page.mouse.click(*(await at(9, 6)))                     # afet noktası
        await page.fill('#edProps [data-p="koli"]', '80')
        await page.click('#edProps [data-urg="5"]')
        await page.click('[data-et="road"]')
        for x, y in ((1, 1), (5, 3), (9, 6)):                         # depo → yeni kavşak → afet noktası
            await page.mouse.click(*(await at(x, y)))
        await page.keyboard.press('Escape')
        counts = await page.evaluate('[ed.nodes.length, ed.roads.length, ed.vehicles.length]')
        ok('Depo, afet noktası, kavşak ve yollar tıklayarak eklenir', counts == [3, 2, 1], counts)
        ok('Kontrol listesi her şeyi onaylar', not await page.is_disabled('#edStart') and
           'Her afet noktasına depodan yol var' in await page.inner_text('#edCheck'))
        await page.click('[data-et="sec"]')
        await page.mouse.click(*(await at(1, 1)))
        await page.click('#edProps [data-vadd="logistics"]')
        ok('Depoya araç eklenir', await page.evaluate('ed.vehicles.length') == 2)
        start = await at(5, 3)
        await page.mouse.move(*start)
        await page.mouse.down()
        await page.mouse.move(start[0] + 60, start[1] - 40, steps=6)
        await page.mouse.up()
        moved = await page.evaluate("ed.nodes.find(n => n.type === 'junction')")
        ok('Nokta sürüklenerek taşınır', (moved['x'], moved['y']) != (5, 3), (moved['x'], moved['y']))
        await shot(page, '13_editor_cizim')
        await page.click('#edStart')
        await page.wait_for_timeout(700)
        ok('Kendi senaryom simülasyonda açılır', await page.evaluate("STATE.preset === 'ozel' && !editing") and
           await page.is_visible('#editBtn'))
        await page.click('#runBtn')
        await page.wait_for_timeout(600)
        ok('Kendi senaryomda 80 koli teslim edilir', await page.evaluate('STATE.snapshot.logistics.delivered') == 80)
        await page.click('#mOptimal')
        await page.wait_for_timeout(500)
        ok('Kendi senaryomda yöntem değiştirilebilir', await page.evaluate("STATE.preset === 'ozel' && STATE.method === 'optimal'"))
        await page.click('#editBtn')
        await page.wait_for_timeout(300)
        ok('Düzenle çizimi geri getirir', await page.evaluate('editing && ed.nodes.length') == 3)
        await page.click('#edSample')
        await page.click('#edSample')
        await page.wait_for_timeout(200)
        ok('Örnek senaryo yüklenir', await page.evaluate('ed.nodes.length') == 11)
        await page.click('#edStart')
        await page.wait_for_timeout(700)
        await page.click('#runBtn')
        await page.wait_for_timeout(600)
        ok('Örnek senaryo sonuna kadar çalışır', await page.evaluate('!STATE.snapshot.can_advance && STATE.snapshot.logistics.delivered > 0'))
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
