"""9. hafta dayanıklılık deneyi: rastgele yol kapanmalarında atama politikaları.

Tasarım (eşleştirilmiş, tekrarlanabilir):
  * Bölgesel ağ, 12 araçlı filo, A* ve hasar katsayısı 2.
  * Her tohum için k yol (k = 10, 30, 60; 329 kapatılabilir yoldan) rastgele seçilir ve ilk varış adımından
    sonra kapatılır. Seçim, o anda hiçbir politikada üzerinde araç bulunmayan
    açık/hasarlı yollar arasından yapılır; böylece aynı kapanmalar bütün
    politikalara uygulanır (eşleştirilmiş tasarım).
  * Politikalar: açgözlü (6.–8. hafta varsayılanı), optimal eşleştirme,
    kısmi teslimat + büyük araç koruması (0,5).
  * Ölçütler: teslim edilen koli, araçta kalan koli, hedefe varan ekip, beklemede
    kalan araç, yeniden rota alan araç, koli ağırlıklı ortalama teslim süresi.
  * İstatistik: ortalama, standart sapma, %95 güven aralığı (normal yaklaşımı),
    açgözlüye göre eşleştirilmiş fark, kazanma/eşitlik/kaybetme sayısı ve kesin
    işaret testi p değeri (iki yönlü).

Çıktılar (varsayılan output/dayaniklilik): sonuclar.json, dayaniklilik.svg.
Yayımlanan kayıt: docs/deneyler/dayaniklilik_sonuclar.json, docs/dayaniklilik.svg.
"""

import argparse
from html import escape
import json
from math import comb, sqrt
from pathlib import Path
import random
from statistics import NormalDist, mean, stdev
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ayros.assignment import PartialPolicy, load_dispatch
from ayros.console import safe_console
from ayros.scenario import load_scenario
from ayros.simulation import Simulation

SCENARIO = 'data/bolgesel_ag.json'
FLEET = 'data/gorev_senaryosu_12_arac.json'
POLICIES = {
    'acgozlu': ('Açgözlü', dict(method='greedy', partial=PartialPolicy())),
    'optimal': ('Optimal eşleştirme', dict(method='optimal', partial=PartialPolicy())),
    'kismi_koruma': ('Kısmi teslimat + koruma 0,5', dict(method='greedy', partial=PartialPolicy(True, 0.5))),
}
CLOSURES = (10, 30, 60)
Z95 = NormalDist().inv_cdf(0.975)


def _load():
    graph = load_scenario(ROOT / SCENARIO).graph
    return graph, load_dispatch(ROOT / FLEET, graph)


def _run(graph, fleet, policy, closed):
    """closed: kapatılacak yol listesi veya {yol: durum} sözlüğü (ilk varıştan sonra uygulanır)."""
    sim = Simulation(graph, fleet, **POLICIES[policy][1])
    state = sim.step() if sim.snapshot()['can_advance'] else sim.snapshot()
    if closed:
        state = sim.change_roads(dict(closed) if isinstance(closed, dict) else {road: 'closed' for road in closed})
    while state['can_advance']:
        state = sim.step()
    weighted = [(e['time_min'], e['quantity']) for e in state['events'] if e['kind'] in ('delivered', 'partially_delivered')]
    koli = sum(q for _, q in weighted)
    return {
        'teslim_koli': state['logistics']['delivered'],
        'aracta_kalan_koli': state['logistics']['reserved'],
        'ekip_varisi': sum(t['team_arrived'] for t in state['tasks']),
        'bekleyen_arac': sum(v['status'] == 'blocked' for v in state['vehicles']),
        'yeniden_rota_alan_arac': sum(v['reroutes'] > 0 for v in state['vehicles']),
        'ortalama_teslim_dk': round(sum(t * q for t, q in weighted) / koli, 3) if koli else None,
    }


def _closable(graph, fleet):
    """İlk varış adımından sonra hiçbir politikada dolu olmayan, kapatılabilir yollar."""
    occupied = set()
    for policy in POLICIES:
        sim = Simulation(graph, fleet, **POLICIES[policy][1])
        state = sim.step()
        occupied |= {v['edge_id'] for v in state['vehicles'] if v['edge_id']}
        roads = state['roads']
    return sorted(r for r, status in roads.items() if status != 'closed' and r not in occupied)


def _stats(values):
    values = [v for v in values if v is not None]
    m = mean(values)
    sd = stdev(values) if len(values) > 1 else 0.0
    half = Z95 * sd / sqrt(len(values)) if len(values) > 1 else 0.0
    return {'n': len(values), 'ortalama': round(m, 3), 'std': round(sd, 3),
            'ga95': [round(m - half, 3), round(m + half, 3)], 'min': min(values), 'max': max(values)}


def _sign_test(wins, losses):
    n = wins + losses
    if n == 0:
        return 1.0
    k = min(wins, losses)
    return round(min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n), 6)


def experiment(seeds=100, closures=CLOSURES, base_seed=2026):
    graph, fleet = _load()
    candidates = _closable(graph, fleet)
    baseline = {p: _run(graph, fleet, p, ()) for p in POLICIES}
    runs = []
    for k in closures:
        for seed in range(seeds):
            rng = random.Random(f'{base_seed}-{k}-{seed}')
            closed = sorted(rng.sample(candidates, k))
            runs.append({'k': k, 'tohum': seed, 'kapanan_yollar': closed,
                         **{p: _run(graph, fleet, p, closed) for p in POLICIES}})
    summary = []
    for k in closures:
        group = [r for r in runs if r['k'] == k]
        row = {'k': k, 'politikalar': {}}
        for p in POLICIES:
            row['politikalar'][p] = {
                'teslim_koli': _stats([r[p]['teslim_koli'] for r in group]),
                'ekip_varisi_ort': round(mean(r[p]['ekip_varisi'] for r in group), 3),
                'en_az_bir_arac_bekledi_yuzde': round(100 * sum(r[p]['bekleyen_arac'] > 0 for r in group) / len(group), 1),
                'aracta_kalan_koli_ort': round(mean(r[p]['aracta_kalan_koli'] for r in group), 3),
                'ortalama_teslim_dk': _stats([r[p]['ortalama_teslim_dk'] for r in group]),
                'kayip_koli_ort': round(baseline[p]['teslim_koli'] - mean(r[p]['teslim_koli'] for r in group), 3),
                'teslim_suresi_artisi_dk': round(mean(r[p]['ortalama_teslim_dk'] for r in group)
                                                 - baseline[p]['ortalama_teslim_dk'], 3),
                'yeniden_rota_alan_arac_ort': round(mean(r[p]['yeniden_rota_alan_arac'] for r in group), 3),
            }
            if p != 'acgozlu':
                diffs = [r[p]['teslim_koli'] - r['acgozlu']['teslim_koli'] for r in group]
                wins = sum(d > 0 for d in diffs)
                losses = sum(d < 0 for d in diffs)
                row['politikalar'][p]['acgozluye_gore'] = {
                    'fark_koli': _stats(diffs), 'kazanma': wins, 'esitlik': len(diffs) - wins - losses,
                    'kaybetme': losses, 'isaret_testi_p': _sign_test(wins, losses)}
        summary.append(row)
    return {'schema_version': 1, 'senaryo': SCENARIO, 'filo': FLEET, 'tohum_sayisi': seeds,
            'temel_tohum': base_seed, 'kapatilabilir_yol_sayisi': len(candidates),
            'politikalar': {p: POLICIES[p][0] for p in POLICIES},
            'yontem': 'Kapanmalar ilk varış adımından sonra uygulanır; aynı kapanmalar bütün politikalara uygulanır. '
                      'Güven aralığı normal yaklaşımıyla, p değeri kesin iki yönlü işaret testiyledir.',
            'kapanmasiz': baseline, 'ozet': summary, 'kosular': runs}


def draw(result):
    """Kapanan yol sayısına göre koli ağırlıklı ortalama teslim süresi (%95 GA) ve teslim edilen koli."""
    colors = {'acgozlu': '#94a3b8', 'optimal': '#2563eb', 'kismi_koruma': '#0f766e'}
    W, H = 1000, 500
    x0, x1, y0, y1 = 90, 960, 70, 370
    hi = 50
    sy = (y1 - y0) / hi
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">',
           '<title id="t">Rastgele yol kapanmalarında teslim süresi ve teslim edilen koli</title>',
           f'<desc id="d">{result["tohum_sayisi"]} tohum; koli ağırlıklı ortalama teslim süresi, %95 güven aralığı ve ortalama teslim edilen koli. Değerler simülasyon motoru çıktısıdır.</desc>',
           f'<rect width="{W}" height="{H}" fill="#fff"/>',
           '<style>text{font-family:Arial,sans-serif;fill:#172033}.h{font-size:19px;font-weight:700}.s{font-size:13px;fill:#475569}.b{font-size:14px}.v{font-size:12.5px;font-weight:700}.k{font-size:12px;fill:#334155}</style>',
           f'<text x="20" y="32" class="h">Rastgele yol kapanmalarında koli ağırlıklı ortalama teslim süresi (n = {result["tohum_sayisi"]} tohum)</text>']
    for v in range(0, hi + 1, 10):
        y = y1 - v * sy
        svg.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="#e2e8f0"/><text x="{x0 - 10}" y="{y + 4:.1f}" class="s" text-anchor="end">{v} dk</text>')
    groups = [('Kapanma yok', {p: ({'ortalama': result['kapanmasiz'][p]['ortalama_teslim_dk'], 'ga95': None},
                                  result['kapanmasiz'][p]['teslim_koli']) for p in POLICIES})]
    groups += [(f'{r["k"]} yol kapalı', {p: (r['politikalar'][p]['ortalama_teslim_dk'],
                                            r['politikalar'][p]['teslim_koli']['ortalama']) for p in POLICIES})
               for r in result['ozet']]
    gw = (x1 - x0) / len(groups)
    bw = 50
    for gi, (label, vals) in enumerate(groups):
        cx = x0 + gw * (gi + 0.5)
        for pi, p in enumerate(POLICIES):
            stats, koli = vals[p]
            x = cx + (pi - 1) * (bw + 10) - bw / 2
            m = stats['ortalama']
            y = y1 - m * sy
            svg.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw}" height="{y1 - y:.1f}" fill="{colors[p]}"/>')
            top = y
            if stats['ga95']:
                a, b = (y1 - v * sy for v in stats['ga95'])
                mx = x + bw / 2
                svg.append(f'<path d="M{mx:.1f},{a:.1f}V{b:.1f}M{mx - 7:.1f},{a:.1f}H{mx + 7:.1f}M{mx - 7:.1f},{b:.1f}H{mx + 7:.1f}" stroke="#111827" stroke-width="1.6"/>')
                top = b
            svg.append(f'<text x="{x + bw / 2:.1f}" y="{top - 6:.1f}" class="v" text-anchor="middle">{m:.1f}</text>'.replace(f'>{m:.1f}<', f'>{m:.1f}<'.replace('.', ',')))
            svg.append(f'<text x="{x + bw / 2:.1f}" y="{y1 + 18}" class="k" text-anchor="middle">{koli:.0f}</text>')
        svg.append(f'<text x="{cx:.1f}" y="{y1 + 42}" class="b" text-anchor="middle">{label}</text>')
    svg.append(f'<line x1="{x0}" y1="{y1}" x2="{x1}" y2="{y1}" stroke="#64748b"/>')
    svg.append(f'<text x="{x0 - 10}" y="{y1 + 18}" class="k" text-anchor="end">koli:</text>')
    lx = x0
    for p in POLICIES:
        svg.append(f'<rect x="{lx}" y="{H - 52}" width="16" height="16" fill="{colors[p]}"/><text x="{lx + 22}" y="{H - 39}" class="b">{escape(result["politikalar"][p])}</text>')
        lx += 280
    svg.append(f'<text x="20" y="{H - 12}" class="s">Çubuk: koli ağırlıklı ortalama teslim süresi; çizgi: %95 güven aralığı; alttaki sayı: ortalama teslim edilen koli (930 içinde).</text>')
    svg.append('</svg>')
    return '\n'.join(svg) + '\n'


def main(argv=None):
    safe_console()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--output', type=Path, default=ROOT / 'output/dayaniklilik')
    parser.add_argument('--seeds', type=int, default=100)
    args = parser.parse_args(argv)
    if args.seeds < 2:
        print('Hata: en az 2 tohum gerekir.', file=sys.stderr)
        return 1
    result = experiment(args.seeds)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / 'sonuclar.json').write_text(json.dumps(result, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    (args.output / 'dayaniklilik.svg').write_text(draw(result), encoding='utf-8')
    print(f'Kapanmasız: ' + ' | '.join(f'{POLICIES[p][0]} {result["kapanmasiz"][p]["teslim_koli"]} koli' for p in POLICIES))
    for row in result['ozet']:
        print(f'{row["k"]} yol kapalı ({result["tohum_sayisi"]} tohum):')
        for p, r in row['politikalar'].items():
            s = r['teslim_koli']
            extra = ''
            if 'acgozluye_gore' in r:
                c = r['acgozluye_gore']
                extra = (f' | açgözlüye göre {c["fark_koli"]["ortalama"]:+.1f} koli '
                         f'(GA %95 {c["fark_koli"]["ga95"][0]:+.1f}…{c["fark_koli"]["ga95"][1]:+.1f}), '
                         f'K/E/K {c["kazanma"]}/{c["esitlik"]}/{c["kaybetme"]}, '
                         f'p{"<0,001" if c["isaret_testi_p"] < 0.001 else "=" + format(c["isaret_testi_p"], ".3g")}')
            print(f'   {POLICIES[p][0]}: {s["ortalama"]:.1f} koli (GA %95 {s["ga95"][0]:.1f}–{s["ga95"][1]:.1f}) | '
                  f'teslim süresi {r["ortalama_teslim_dk"]["ortalama"]:.1f} dk (+{r["teslim_suresi_artisi_dk"]:.1f}) | '
                  f'bekleyen araç olan koşu %{r["en_az_bir_arac_bekledi_yuzde"]:.0f}{extra}')
    print(f'Çıktılar: {args.output}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
