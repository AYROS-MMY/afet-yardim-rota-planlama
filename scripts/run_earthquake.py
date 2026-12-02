"""9. hafta deprem deneyi: mekânsal olarak kümelenmiş hasarda atama politikaları.

Tasarım (eşleştirilmiş, tekrarlanabilir):
  * Bölgesel ağ, 12 araçlı filo. Deprem merkezi ağın sınır kutusu içinde düzgün
    rastgele seçilir; hasar ayros/deprem.py modeliyle uzaklığa göre azalır.
  * İki şiddet: orta (yarıçap 4 km, şiddet 0,6) ve şiddetli (yarıçap 7 km, şiddet 0,9).
  * Her şiddet için 100 deprem; hasar ilk varış adımından sonra uygulanır. O anda
    herhangi bir politikada üzerinde araç bulunan yollar korunur, böylece aynı
    hasar üç politikaya uygulanır.
  * Ölçütler dayanıklılık deneyiyle aynıdır; ek olarak hiçbir merkezden
    ulaşılamayan afet noktası sayısı raporlanır.

Çıktılar (varsayılan output/deprem): sonuclar.json, deprem.svg.
Yayımlanan kayıt: docs/deneyler/deprem_sonuclar.json, docs/deprem.svg.
"""

import argparse
from html import escape
import json
from pathlib import Path
import random
from statistics import mean
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ayros.console import safe_console
from ayros.deprem import Earthquake, earthquake_changes
from ayros.model import Graph, NodeType, RoadStatus
from ayros.routing import find_shortest_path
from scripts.run_robustness import POLICIES, _closable, _load, _run, _sign_test, _stats

LEVELS = {'orta': ('Orta (4 km, 0,6)', 4.0, 0.6), 'siddetli': ('Şiddetli (7 km, 0,9)', 7.0, 0.9)}


def _isolated(graph, changes):
    roads = [r if r.id not in changes else r.__class__(**{**r.__dict__, 'status': RoadStatus(changes[r.id])})
             for r in graph.roads.values()]
    damaged = Graph(list(graph.nodes.values()), roads)
    centers = [n.id for n in graph.nodes.values() if n.node_type == NodeType.AID_CENTER]
    targets = sorted(n.id for n in graph.nodes.values() if n.node_type == NodeType.DISASTER_AREA)
    base = {t for t in targets if any(find_shortest_path(graph, c, t).found for c in centers)}
    return sorted(t for t in base if not any(find_shortest_path(damaged, c, t).found for c in centers))


def experiment(quakes=100, base_seed=2026):
    graph, fleet = _load()
    protected = set(graph.roads) - set(_closable(graph, fleet)) - {r.id for r in graph.roads.values()
                                                                    if r.status == RoadStatus.CLOSED}
    xs = [n.x_km for n in graph.nodes.values()]
    ys = [n.y_km for n in graph.nodes.values()]
    baseline = {p: _run(graph, fleet, p, ()) for p in POLICIES}
    runs = []
    for level, (_, radius, severity) in LEVELS.items():
        for i in range(quakes):
            rng = random.Random(f'{base_seed}-{level}-{i}')
            x, y = round(rng.uniform(min(xs), max(xs)), 2), round(rng.uniform(min(ys), max(ys)), 2)
            changes = earthquake_changes(graph, Earthquake(x, y, radius, severity, i), skip=protected)
            runs.append({'siddet': level, 'deprem': i, 'merkez_km': [x, y],
                         'kapanan_yol': sum(v == 'closed' for v in changes.values()),
                         'hasarlanan_yol': sum(v == 'damaged' for v in changes.values()),
                         'ulasilamayan_hedefler': _isolated(graph, changes),
                         **{p: _run(graph, fleet, p, changes) for p in POLICIES}})
    summary = []
    for level, (label, radius, severity) in LEVELS.items():
        group = [r for r in runs if r['siddet'] == level]
        row = {'siddet': level, 'etiket': label, 'yaricap_km': radius, 'siddet_katsayisi': severity,
               'kapanan_yol_ort': round(mean(r['kapanan_yol'] for r in group), 2),
               'hasarlanan_yol_ort': round(mean(r['hasarlanan_yol'] for r in group), 2),
               'en_az_bir_hedef_ulasilamaz_yuzde': round(100 * sum(bool(r['ulasilamayan_hedefler']) for r in group) / len(group), 1),
               'politikalar': {}}
        for p in POLICIES:
            row['politikalar'][p] = {
                'teslim_koli': _stats([r[p]['teslim_koli'] for r in group]),
                'aracta_kalan_koli_ort': round(mean(r[p]['aracta_kalan_koli'] for r in group), 3),
                'ekip_varisi_ort': round(mean(r[p]['ekip_varisi'] for r in group), 3),
                'en_az_bir_arac_bekledi_yuzde': round(100 * sum(r[p]['bekleyen_arac'] > 0 for r in group) / len(group), 1),
                'ortalama_teslim_dk': _stats([r[p]['ortalama_teslim_dk'] for r in group]),
                'kayip_koli_ort': round(baseline[p]['teslim_koli'] - mean(r[p]['teslim_koli'] for r in group), 3),
            }
            if p != 'acgozlu':
                diffs = [r[p]['teslim_koli'] - r['acgozlu']['teslim_koli'] for r in group]
                wins, losses = sum(d > 0 for d in diffs), sum(d < 0 for d in diffs)
                row['politikalar'][p]['acgozluye_gore'] = {
                    'fark_koli': _stats(diffs), 'kazanma': wins, 'esitlik': len(diffs) - wins - losses,
                    'kaybetme': losses, 'isaret_testi_p': _sign_test(wins, losses)}
        summary.append(row)
    return {'schema_version': 1, 'senaryo': 'data/bolgesel_ag.json', 'filo': 'data/gorev_senaryosu_12_arac.json',
            'deprem_sayisi': quakes, 'temel_tohum': base_seed,
            'politikalar': {p: POLICIES[p][0] for p in POLICIES},
            'model': 'ayros/deprem.py: kapanma olasılığı şiddet×t², hasar olasılığı 1,5×şiddet×t, t = 1 − uzaklık/yarıçap; '
                     'köprülerde kapanma ×1,5. Modelleme varsayımıdır.',
            'kapanmasiz': baseline, 'ozet': summary, 'kosular': runs}


def draw(result):
    colors = {'acgozlu': '#94a3b8', 'optimal': '#2563eb', 'kismi_koruma': '#0f766e'}
    W, H = 1000, 510
    x0, x1, y0, y1 = 90, 960, 70, 360
    lo, hi = 0, 600
    sy = (y1 - y0) / (hi - lo)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">',
           '<title id="t">Deprem senaryolarında teslim edilen koli</title>',
           f'<desc id="d">Her şiddet için {result["deprem_sayisi"]} rastgele deprem merkezi; ortalama ve %95 güven aralığı. Değerler simülasyon motoru çıktısıdır.</desc>',
           f'<rect width="{W}" height="{H}" fill="#fff"/>',
           '<style>text{font-family:Arial,sans-serif;fill:#172033}.h{font-size:19px;font-weight:700}.s{font-size:13px;fill:#475569}.b{font-size:14px}.v{font-size:12.5px;font-weight:700}.k{font-size:12px;fill:#334155}</style>',
           f'<text x="20" y="32" class="h">Deprem senaryolarında teslim edilen koli (her şiddet için {result["deprem_sayisi"]} deprem, ortalama ve %95 GA)</text>']
    for v in range(lo, hi + 1, 100):
        y = y1 - (v - lo) * sy
        svg.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="#e2e8f0"/><text x="{x0 - 10}" y="{y + 4:.1f}" class="s" text-anchor="end">{v}</text>')
    groups = [('Deprem yok', None, {p: ({'ortalama': result['kapanmasiz'][p]['teslim_koli'], 'ga95': None}, None) for p in POLICIES})]
    for r in result['ozet']:
        groups.append((r['etiket'], r, {p: (r['politikalar'][p]['teslim_koli'], r['politikalar'][p]['en_az_bir_arac_bekledi_yuzde'])
                                         for p in POLICIES}))
    gw = (x1 - x0) / len(groups)
    bw = 54
    for gi, (label, row, vals) in enumerate(groups):
        cx = x0 + gw * (gi + 0.5)
        for pi, p in enumerate(POLICIES):
            stats, blocked = vals[p]
            x = cx + (pi - 1) * (bw + 12) - bw / 2
            m = stats['ortalama']
            y = y1 - (m - lo) * sy
            svg.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw}" height="{y1 - y:.1f}" fill="{colors[p]}"/>')
            top = y
            if stats['ga95']:
                a, b = (y1 - (v - lo) * sy for v in stats['ga95'])
                mx = x + bw / 2
                svg.append(f'<path d="M{mx:.1f},{a:.1f}V{b:.1f}M{mx - 7:.1f},{a:.1f}H{mx + 7:.1f}M{mx - 7:.1f},{b:.1f}H{mx + 7:.1f}" stroke="#111827" stroke-width="1.6"/>')
                top = b
            svg.append(f'<text x="{x + bw / 2:.1f}" y="{top - 6:.1f}" class="v" text-anchor="middle">{m:.0f}</text>')
            if blocked is not None:
                svg.append(f'<text x="{x + bw / 2:.1f}" y="{y1 + 18}" class="k" text-anchor="middle">%{blocked:.0f}</text>')
        svg.append(f'<text x="{cx:.1f}" y="{y1 + 42}" class="b" text-anchor="middle">{escape(label)}</text>')
        if row:
            svg.append(f'<text x="{cx:.1f}" y="{y1 + 60}" class="s" text-anchor="middle">ort. {str(row["kapanan_yol_ort"]).replace(".", ",")} yol kapalı, '
                       f'{str(row["hasarlanan_yol_ort"]).replace(".", ",")} hasarlı</text>')
            svg.append(f'<text x="{cx:.1f}" y="{y1 + 77}" class="s" text-anchor="middle">hedefi kopan deprem: %{row["en_az_bir_hedef_ulasilamaz_yuzde"]:.0f}</text>')
    svg.append(f'<line x1="{x0}" y1="{y1}" x2="{x1}" y2="{y1}" stroke="#64748b"/>')
    svg.append(f'<text x="{x0 - 10}" y="{y1 + 18}" class="k" text-anchor="end">bekleyen:</text>')
    lx = x0
    for p in POLICIES:
        svg.append(f'<rect x="{lx}" y="{H - 44}" width="16" height="16" fill="{colors[p]}"/><text x="{lx + 22}" y="{H - 31}" class="b">{escape(result["politikalar"][p])}</text>')
        lx += 280
    svg.append(f'<text x="20" y="{H - 8}" class="s">Çubuk: ortalama teslim edilen koli (930 içinde); çizgi: %95 güven aralığı; alttaki yüzde: en az bir aracın yolda beklediği depremler.</text>')
    svg.append('</svg>')
    return '\n'.join(svg) + '\n'


def main(argv=None):
    safe_console()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--output', type=Path, default=ROOT / 'output/deprem')
    parser.add_argument('--quakes', type=int, default=100)
    args = parser.parse_args(argv)
    if args.quakes < 2:
        print('Hata: en az 2 deprem gerekir.', file=sys.stderr)
        return 1
    result = experiment(args.quakes)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / 'sonuclar.json').write_text(json.dumps(result, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    (args.output / 'deprem.svg').write_text(draw(result), encoding='utf-8')
    for row in result['ozet']:
        print(f'{row["etiket"]}: ort. {row["kapanan_yol_ort"]} yol kapalı, {row["hasarlanan_yol_ort"]} hasarlı; '
              f'en az bir hedefin ulaşılamadığı deprem oranı %{row["en_az_bir_hedef_ulasilamaz_yuzde"]:.0f}')
        for p, r in row['politikalar'].items():
            s = r['teslim_koli']
            extra = ''
            if 'acgozluye_gore' in r:
                c = r['acgozluye_gore']
                pv = c['isaret_testi_p']
                extra = (f' | açgözlüye göre {c["fark_koli"]["ortalama"]:+.1f} (GA {c["fark_koli"]["ga95"][0]:+.1f}…{c["fark_koli"]["ga95"][1]:+.1f}), '
                         f'K/E/K {c["kazanma"]}/{c["esitlik"]}/{c["kaybetme"]}, p{"<0,001" if pv < 0.001 else "=" + format(pv, ".3g")}')
            print(f'   {POLICIES[p][0]}: {s["ortalama"]:.1f} koli (GA {s["ga95"][0]:.1f}–{s["ga95"][1]:.1f}) | '
                  f'araçta kalan {r["aracta_kalan_koli_ort"]:.1f} | bekleyen araçlı deprem %{r["en_az_bir_arac_bekledi_yuzde"]:.0f} | '
                  f'teslim süresi {r["ortalama_teslim_dk"]["ortalama"]:.1f} dk{extra}')
    print(f'Çıktılar: {args.output}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
