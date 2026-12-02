"""Uçtan uca doğrulama: python -m ayros.dogrula

Final teslimi öncesinde tek komutla şunları kontrol eder:
  1. Ortam: Python sürümü ve proje klasörü
  2. Veri dosyaları: data/ içindeki her JSON doğru türde yüklenebiliyor mu
  3. Rapor sayıları: haftalık raporlarda yazan sayılar uygulamadan aynen çıkıyor mu
     (beklenen değerler docs/rapor_sayilari.json dosyasındadır)
  4. Arayüz: yerel sunucu açılıyor ve bütün hazır senaryolar sonuna kadar çalışıyor mu

--tam ile bütün birim testleri de çalıştırılır. Çıkış kodu: 0 = hepsi geçti, 1 = en az bir hata.
"""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import threading
import time
from urllib.request import Request, urlopen

from .assignment import PartialPolicy, assign_vehicles, load_dispatch
from .console import safe_console
from .priority import load_priority_policy
from .scenario import load_scenario
from .simulate import load_events
from .simulation import Simulation

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = ROOT / 'docs' / 'rapor_sayilari.json'
MIN_PYTHON = (3, 11)

# Ağa bağlı veri dosyaları hangi ağla yüklenir.
NETWORK_OF = {
    'arac_senaryosu.json': 'bolgesel_ag.json',
    'gorev_senaryosu.json': 'bolgesel_ag.json',
    'gorev_senaryosu_12_arac.json': 'bolgesel_ag.json',
    'hafta7_bolgesel_kopru_kapanmasi.json': 'bolgesel_ag.json',
    'hafta7_bolgesel_kopruler_hasarli.json': 'bolgesel_ag.json',
    'hafta7_bolgesel_tum_kopruler_kapali.json': 'bolgesel_ag.json',
    'hafta7_mikro_arac.json': 'hafta7_mikro_ag.json',
    'hafta7_yol_izolasyon.json': 'hafta7_mikro_ag.json',
    'hafta7_yol_kapanmasi.json': 'hafta7_mikro_ag.json',
    'hafta8_tek_bolge.json': 'hafta8_kismi_ag.json',
    'hafta8_iki_bolge.json': 'hafta8_kismi_ag.json',
    'hafta8_kismi_sonra_kapanma.json': 'hafta8_kismi_ag.json',
    'hafta8_kismi_sonra_izolasyon.json': 'hafta8_kismi_ag.json',
    'egitim_kasaba_filo.json': 'egitim_kasaba.json',
    'egitim_kopru_yikiliyor.json': 'egitim_kasaba.json',
    'sehir_izgara_filo.json': 'sehir_izgara.json',
    'dag_koyleri_filo.json': 'dag_koyleri.json',
    'nehir_deltasi_filo.json': 'nehir_deltasi.json',
}


class Report:
    def __init__(self):
        self.items = []

    def add(self, section, ok, message):
        self.items.append({'section': section, 'ok': bool(ok), 'message': message})
        print(f'  [{"TAMAM" if ok else "HATA "}] {message}')

    @property
    def failed(self):
        return [i for i in self.items if not i['ok']]


def check_environment(report):
    version = sys.version_info
    ok = version[:2] >= MIN_PYTHON
    report.add('ortam', ok, f'Python {version.major}.{version.minor}.{version.micro}'
               + ('' if ok else f' (en az {MIN_PYTHON[0]}.{MIN_PYTHON[1]} gerekli)'))
    for folder in ('data', 'docs', 'ayros', 'tests'):
        report.add('ortam', (ROOT / folder).is_dir(), f'{folder}/ klasörü bulundu' if (ROOT / folder).is_dir()
                   else f'{folder}/ klasörü yok: komutu proje klasöründe çalıştırın')


def check_data(report):
    graphs = {}
    for path in sorted((ROOT / 'data').glob('*.json')):
        name = path.name
        try:
            raw = json.loads(path.read_text(encoding='utf-8-sig'))
            if 'nodes' in raw:
                scenario = load_scenario(path)
                graphs[name] = scenario.graph
                detail = f'ağ: {len(scenario.graph.nodes)} düğüm, {len(scenario.graph.roads)} yol'
            elif 'urgency_weight' in raw:
                load_priority_policy(path)
                detail = 'öncelik politikası'
            elif name in NETWORK_OF:
                network = NETWORK_OF[name]
                graph = graphs.get(network) or load_scenario(ROOT / 'data' / network).graph
                graphs[network] = graph
                if 'events' in raw:
                    events = load_events(path, graph)
                    detail = f'yol olayı ({sum(len(c) for c in events.values())} değişiklik) → {network}'
                else:
                    fleet = load_dispatch(path, graph)
                    detail = f'filo: {len(fleet.vehicles)} araç → {network}'
            else:
                report.add('veri', False, f'{name}: hangi ağla kullanılacağı bilinmiyor (NETWORK_OF listesine ekleyin)')
                continue
            report.add('veri', True, f'{name} — {detail}')
        except Exception as error:  # Her dosya için anlaşılır tek satır.
            report.add('veri', False, f'{name}: {error}')


def _run(scenario, fleet, events=None, partial=PartialPolicy()):
    graph = load_scenario(ROOT / scenario).graph
    sim = Simulation(graph, load_dispatch(ROOT / fleet, graph), partial=partial)
    pending = load_events(ROOT / events, graph) if events else {}
    state = sim.snapshot()
    while True:
        if state['step'] in pending:
            state = sim.change_roads(pending.pop(state['step']))
        if not state['can_advance']:
            return state
        state = sim.step()


def actual_values():
    """Raporlarda geçen sayıları uygulamadan yeniden hesapla."""
    values = {}
    graph = load_scenario(ROOT / 'data/bolgesel_ag.json').graph
    for key, fleet in (('h6_12_arac', 'gorev_senaryosu_12_arac.json'), ('h6_9_arac', 'gorev_senaryosu.json')):
        entries = assign_vehicles(graph, load_dispatch(ROOT / 'data' / fleet, graph))
        values[key] = {
            'atanan_gorev': sum(e.vehicle is not None for e in entries),
            'toplam_gorev': len(entries),
            'planlanan_koli': sum(e.demand for e in entries if e.vehicle and e.service == 'logistics'),
            'toplam_koli': sum(e.demand for e in entries if e.service == 'logistics'),
        }
        if key == 'h6_12_arac':
            a08 = next(e for e in entries if e.need.node.id == 'A08' and e.service == 'logistics')
            values['h6_a08_lojistik'] = {'arac': a08.vehicle.id, 'sure_dk': round(a08.route.cost_min, 3)}
    normal = _run('data/bolgesel_ag.json', 'data/gorev_senaryosu_12_arac.json')
    values['h7_normal'] = {'ulasan_arac': sum(v['status'] == 'arrived' for v in normal['vehicles']),
                           'teslim_koli': normal['logistics']['delivered']}
    bridge = _run('data/bolgesel_ag.json', 'data/gorev_senaryosu_12_arac.json', 'data/hafta7_bolgesel_kopru_kapanmasi.json')
    s02 = next(v for v in bridge['vehicles'] if v['id'] == 'S02')
    values['h7_kopru_kapanmasi'] = {'s02_varis_dk': round(s02['arrival_at'], 3), 's02_yeniden_rota': s02['reroutes']}
    closed = _run('data/bolgesel_ag.json', 'data/gorev_senaryosu_12_arac.json', 'data/hafta7_bolgesel_tum_kopruler_kapali.json')
    values['h7_tum_kopruler_kapali'] = {
        'bekleyen_araclar': sorted(v['id'] for v in closed['vehicles'] if v['status'] == 'blocked'),
        'teslim_koli': closed['logistics']['delivered'], 'aracta_kalan_koli': closed['logistics']['reserved']}
    sys.path.insert(0, str(ROOT))
    from scripts.run_week8_experiments import experiments, measurements
    result = json.loads(json.dumps(experiments()))
    by_id = {e['id']: e['results'] for e in result['experiments']}
    values['h8_d1_ilk_yardim_dk'] = {c: by_id['D1'][c]['mean_first_aid_min'] for c in ('kapali', 'acik', 'koruma')}
    values['h8_d2_teslim_koli'] = {c: by_id['D2'][c]['logistics']['delivered'] for c in ('kapali', 'acik', 'koruma')}
    values['h8_d4_teslim_koli'] = {c: by_id['D4'][c]['logistics']['delivered'] for c in ('kapali', 'acik', 'koruma')}
    published = json.loads((ROOT / 'docs/deneyler/hafta8_sonuclar.json').read_text(encoding='utf-8'))
    values['h8_yayimlanan_kayit_ayni'] = result == published
    optimal = assign_vehicles(graph, load_dispatch(ROOT / 'data/gorev_senaryosu_12_arac.json', graph), method='optimal')
    values['h9_optimal_12_arac'] = {
        'acgozlu_koli': values['h6_12_arac']['planlanan_koli'],
        'optimal_koli': sum(e.demand for e in optimal if e.vehicle and e.service == 'logistics'),
        'optimal_atanan_gorev': sum(e.vehicle is not None for e in optimal)}
    summary = measurements(1)['summary']
    values['h8_astar_dugum'] = {'erisilebilir_sorgu': summary['reachable'], 'toplam_sorgu': summary['queries'],
                                'azalma_yuzde': summary['node_reduction_pct']}
    return values


def check_numbers(report):
    expected = json.loads(EXPECTED.read_text(encoding='utf-8'))
    actual = actual_values()
    for item in expected['kontroller']:
        got = actual.get(item['id'])
        ok = got == item['beklenen']
        message = f'{item["kaynak"]} · {item["aciklama"]}'
        if not ok:
            message += f' — beklenen {json.dumps(item["beklenen"], ensure_ascii=False)}, bulunan {json.dumps(got, ensure_ascii=False)}'
        report.add('sayilar', ok, message)


def check_interface(report):
    from .arayuz import create_server
    from .oturum import PRESETS
    try:
        server = create_server(0)
    except OSError as error:
        report.add('arayuz', False, f'Yerel sunucu açılamadı: {error}')
        return
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f'http://127.0.0.1:{server.server_address[1]}'
    try:
        with urlopen(base + '/', timeout=10) as response:
            page_ok = response.status == 200 and b'AYROS MMY' in response.read()
        report.add('arayuz', page_ok, 'Arayüz sayfası yüklendi')
        finished = []
        for key in PRESETS:
            for path, body in (('/api/reset', {'preset': key}), ('/api/run', {})):
                request = Request(base + path, data=json.dumps(body).encode(), method='POST',
                                  headers={'Content-Type': 'application/json'})
                with urlopen(request, timeout=30) as response:
                    state = json.loads(response.read())
            if not state['snapshot']['can_advance']:
                finished.append(key)
        report.add('arayuz', len(finished) == len(PRESETS),
                   f'{len(finished)}/{len(PRESETS)} hazır senaryo arayüz üzerinden sonuna kadar çalıştı')
    except Exception as error:
        report.add('arayuz', False, f'Arayüz kontrolü başarısız: {error}')
    finally:
        server.shutdown()
        server.server_close()


def check_tests(report):
    started = time.perf_counter()
    result = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests'], cwd=ROOT,
                            capture_output=True, text=True, encoding='utf-8', errors='replace')
    summary = [line for line in result.stderr.splitlines() if line.startswith('Ran ')]
    report.add('testler', result.returncode == 0,
               f'{summary[-1] if summary else "Testler"} ({time.perf_counter() - started:.0f} sn)'
               + ('' if result.returncode == 0 else ' — ayrıntı için: python -m unittest discover -s tests -v'))


def main(argv=None):
    safe_console()
    parser = argparse.ArgumentParser(description='AYROS MMY | Uçtan uca doğrulama')
    parser.add_argument('--tam', action='store_true', help='Bütün birim testlerini de çalıştır')
    parser.add_argument('--json', type=Path, help='Sonuçları JSON olarak kaydet')
    args = parser.parse_args(argv)
    report = Report()
    steps = [('Ortam', check_environment), ('Veri dosyaları', check_data),
             ('Rapor sayıları (docs/rapor_sayilari.json)', check_numbers), ('Arayüz', check_interface)]
    if args.tam:
        steps.append(('Birim testleri', check_tests))
    print('AYROS MMY | Uçtan uca doğrulama')
    for index, (title, check) in enumerate(steps, 1):
        print(f'[{index}/{len(steps)}] {title}')
        if index > 1 and sys.version_info[:2] < MIN_PYTHON:
            report.add(title, False, 'Python sürümü yetersiz olduğu için atlandı')
            continue
        try:
            check(report)
        except Exception as error:
            report.add(title, False, f'Beklenmeyen hata: {error}')
    failed = report.failed
    total = len(report.items)
    print()
    if failed:
        print(f'Sonuç: {total - len(failed)}/{total} kontrol geçti, {len(failed)} hata var.')
    else:
        print(f'Sonuç: {total}/{total} kontrol geçti. Proje teslime hazır.')
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps({'passed': total - len(failed), 'total': total, 'items': report.items},
                                        ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return 1 if failed else 0


if __name__ == '__main__':
    raise SystemExit(main())
