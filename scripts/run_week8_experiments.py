"""8. hafta deneyleri: kısmi teslimat açık/kapalı, büyük araç koruması ve ölçümler.

Çıktılar (varsayılan output/hafta8):
  sonuclar.json   Deterministik deney tablosu (docs/deneyler/hafta8_sonuclar.json ile aynı olmalı)
  kismi_teslimat.svg  Mikro deneylerin zaman çizelgesi (docs/hafta8_kismi_teslimat.svg)
  olcumler.json   A*/Dijkstra düğüm sayısı ve hesaplama süreleri (süreler makineye göre değişir)

Kural: aynı senaryo, aynı atama sırası, aynı rota algoritması; yalnız kısmi teslimat
politikası değişir. Üstünlük varsayılmaz; her koşulun kazancı ve kaybı birlikte raporlanır.
"""

import argparse
from html import escape
import json
from pathlib import Path
from statistics import mean, median
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ayros.assignment import PartialPolicy, load_dispatch
from ayros.benchmark import compare_algorithms
from ayros.console import safe_console
from ayros.model import NodeType
from ayros.scenario import load_scenario
from ayros.simulate import load_events
from ayros.simulation import Simulation

MICRO = 'data/hafta8_kismi_ag.json'
REGIONAL = 'data/bolgesel_ag.json'
FLEET_12 = 'data/gorev_senaryosu_12_arac.json'
CONDITIONS = {
    'kapali': ('Kısmi teslimat kapalı (6.–7. hafta kuralı)', PartialPolicy()),
    'acik': ('Kısmi teslimat açık', PartialPolicy(True)),
    'koruma': ('Kısmi teslimat + büyük araç koruması (0,5)', PartialPolicy(True, 0.5)),
}

EXPERIMENTS = [
    ('D1', 'Yakın 80 / uzak 120 kapasite, tek bölge (100 koli)', MICRO, 'data/hafta8_tek_bolge.json', None,
     ['kapali', 'acik', 'koruma']),
    ('D2', 'İki bölge aynı büyük aracı ister (100 + 110 koli)', MICRO, 'data/hafta8_iki_bolge.json', None,
     ['kapali', 'acik', 'koruma']),
    ('D3a', 'İlk varış adımından sonra R3 kapanır', MICRO, 'data/hafta8_tek_bolge.json',
     'data/hafta8_kismi_sonra_kapanma.json', ['kapali', 'acik']),
    ('D3b', 'İlk varış adımından sonra R3 ve R5 kapanır (uzak araç A’ya ulaşamaz)', MICRO, 'data/hafta8_tek_bolge.json',
     'data/hafta8_kismi_sonra_izolasyon.json', ['kapali', 'acik']),
    ('D4', 'Bölgesel ağ, 12 araç, yol olayı yok', REGIONAL, FLEET_12, None, ['kapali', 'acik', 'koruma']),
    ('D5', 'Bölgesel ağ, üç köprü kapalı (1. adımdan sonra)', REGIONAL, FLEET_12,
     'data/hafta7_bolgesel_tum_kopruler_kapali.json', ['kapali', 'acik', 'koruma']),
]


def r3(value):
    return None if value is None else round(value, 3)


def run(scenario_path, fleet_path, events_path, policy):
    scenario = load_scenario(ROOT / scenario_path)
    fleet = load_dispatch(ROOT / fleet_path, scenario.graph)
    events = load_events(ROOT / events_path, scenario.graph) if events_path else {}
    sim = Simulation(scenario.graph, fleet, partial=policy)
    state = sim.snapshot()
    for _ in range(10000):
        if state['step'] in events:
            state = sim.change_roads(events.pop(state['step']))
        if not state['can_advance']:
            break
        state = sim.step()
    return state


def summarize(state):
    logistics = [t for t in state['tasks'] if t['service'] == 'logistics']
    first, full, drops = {}, {}, {}
    for e in state['events']:
        if e['kind'] in ('delivered', 'partially_delivered'):
            first.setdefault(e['task_id'], e['time_min'])
            drops.setdefault(e['task_id'], []).append({'time_min': r3(e['time_min']), 'vehicle': e['vehicle_id'],
                                                       'quantity': e['quantity']})
            if e['kind'] == 'delivered':
                full[e['task_id']] = e['time_min']
    used = [v for v in state['vehicles'] if v['task_id']]
    tasks = []
    for t in sorted(logistics, key=lambda t: t['id']):
        tasks.append({'task': t['id'], 'requested': t['requested'], 'delivered': t['delivered'],
                      'on_vehicle': t['reserved'], 'unassigned': t['unassigned'], 'status': t['status'],
                      'vehicles': t['vehicle_ids'], 'reason': t['reason'],
                      'first_aid_min': r3(first.get(t['id'])), 'full_min': r3(full.get(t['id'])),
                      'deliveries': drops.get(t['id'], [])})
    firsts = [first[t['id']] for t in logistics if t['id'] in first]
    teams = [t for t in state['tasks'] if t['service'] != 'logistics']
    return {
        'logistics': state['logistics'],
        'logistics_tasks_with_aid': len(firsts),
        'logistics_tasks_full': len(full),
        'logistics_tasks_total': len(logistics),
        'team_arrivals': sum(t['team_arrived'] for t in teams),
        'vehicles_used': len(used),
        'vehicles_blocked': sorted(v['id'] for v in state['vehicles'] if v['status'] == 'blocked'),
        'mean_first_aid_min': r3(mean(firsts)) if firsts else None,
        'last_delivery_min': r3(max(firsts + list(full.values()))) if firsts else None,
        'total_vehicle_minutes': r3(sum(v['arrival_at'] for v in used if v['arrival_at'] is not None)),
        'total_distance_km': r3(sum(v['completed_distance_km'] for v in used)),
        'tasks': tasks,
    }


def experiments():
    rows = []
    for key, title, scenario, fleet, events, conditions in EXPERIMENTS:
        results = {}
        for condition in conditions:
            label, policy = CONDITIONS[condition]
            results[condition] = {'label': label, **summarize(run(scenario, fleet, events, policy))}
        rows.append({'id': key, 'title': title, 'scenario': scenario, 'fleet': fleet, 'events': events,
                     'results': results})
    # Koruma eşiği bir deney parametresidir: duyarlılık.
    sweep = []
    for ratio in (0.0, 0.25, 0.5, 0.75):
        policy = PartialPolicy(True, ratio)
        s = summarize(run(REGIONAL, FLEET_12, None, policy))
        sweep.append({'protect_ratio': ratio, 'delivered': s['logistics']['delivered'],
                      'logistics_tasks_with_aid': s['logistics_tasks_with_aid'],
                      'logistics_tasks_full': s['logistics_tasks_full'],
                      'mean_first_aid_min': s['mean_first_aid_min'], 'total_distance_km': s['total_distance_km']})
    return {'schema_version': 1,
            'rules': 'Aynı senaryo, görev sırası (aciliyet → bölge puanı → kimlik), A* rota ve hasar katsayısı 2. '
                     'Yalnız kısmi teslimat politikası değişir. Araç başına tek sefer.',
            'experiments': rows, 'protect_ratio_sweep': sweep}


def measurements(repeats):
    scenario = load_scenario(ROOT / REGIONAL)
    graph = scenario.graph
    centers = sorted(n.id for n in graph.nodes.values() if n.node_type == NodeType.AID_CENTER)
    targets = sorted(n.id for n in graph.nodes.values() if n.node_type == NodeType.DISASTER_AREA)
    rows = []
    for c in centers:
        for t in targets:
            r = compare_algorithms(graph, c, t, repeats=repeats)
            rows.append({'start': c, 'target': t, 'found': r.dijkstra.route.found,
                         'cost_min': r3(r.dijkstra.route.cost_min),
                         'dijkstra_nodes': r.dijkstra.route.settled_nodes, 'astar_nodes': r.astar.route.settled_nodes,
                         'dijkstra_median_ms': round(r.dijkstra.median_ms, 4), 'astar_median_ms': round(r.astar.median_ms, 4)})
    found = [r for r in rows if r['found']]
    summary = {
        'queries': len(rows), 'reachable': len(found),
        'dijkstra_nodes_mean': round(mean(r['dijkstra_nodes'] for r in found), 1),
        'astar_nodes_mean': round(mean(r['astar_nodes'] for r in found), 1),
        'node_reduction_pct': round(100 * (1 - sum(r['astar_nodes'] for r in found) / sum(r['dijkstra_nodes'] for r in found)), 1),
        'dijkstra_ms_median': round(median(r['dijkstra_median_ms'] for r in found), 4),
        'astar_ms_median': round(median(r['astar_median_ms'] for r in found), 4),
        'equal_costs': True,
    }
    return {'schema_version': 1, 'scenario': REGIONAL, 'repeats': repeats,
            'note': 'Süreler makineye ve yüke göre değişir; düğüm sayıları deterministiktir.',
            'summary': summary, 'rows': rows}


def draw(result):
    """D1, D2 ve D3b için görev başına teslimat zaman çizelgesi (motor çıktısı)."""
    exps = {e['id']: e for e in result['experiments']}
    blocks = [('D1', 'D1 · Tek bölge: A noktasına 100 koli (yakında 80, uzakta 120 kapasite)'),
              ('D2', 'D2 · İki bölge aynı büyük aracı ister: A 100 koli, B 110 koli'),
              ('D3b', 'D3b · İlk varış adımından sonra uzak aracın A’ya erişimi kesilir')]
    W, x0, x1, tmax, lane = 1100, 380, 1000, 12, 30
    sx = (x1 - x0) / tmax
    height = 40
    for key, _ in blocks:
        for res in exps[key]['results'].values():
            height += len(res['tasks']) * lane + 26
        height += 70
    height -= 20
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}" role="img" aria-labelledby="t d">',
           '<title id="t">Kısmi teslimat açık/kapalı ve büyük araç koruması</title>',
           '<desc id="d">Mikro deneylerde hangi aracın hangi dakikada kaç koli teslim ettiği. Değerler simülasyon motoru çıktısıdır.</desc>',
           f'<rect width="{W}" height="{height}" fill="#fff"/>',
           '<style>text{font-family:Arial,sans-serif;fill:#172033}.h{font-size:19px;font-weight:700}'
           '.s{font-size:13.5px;fill:#475569}.b{font-size:14.5px}.c{font-size:14.5px;font-weight:700}.w{font-size:12.5px;fill:#fff;font-weight:700}</style>']

    def text(x, y, value, cls='b', anchor='start'):
        svg.append(f'<text x="{x}" y="{y}" class="{cls}" text-anchor="{anchor}">{escape(str(value))}</text>')

    top = 34
    for key, heading in blocks:
        text(20, top, heading, 'h')
        top += 14
        start = top
        for i, res in enumerate(exps[key]['results'].values()):
            h = len(res['tasks']) * lane + 20
            svg.append(f'<rect x="20" y="{top}" width="{W - 40}" height="{h}" rx="6" fill="{"#f8fafc" if i % 2 == 0 else "#fff"}" stroke="#e2e8f0"/>')
            text(32, top + 22, res['label'], 'c')
            log = res['logistics']
            text(32, top + 42, f'Teslim {log["delivered"]}/{log["requested"]} koli · araçta {log["reserved"]} · atanmamış {log["unassigned"]}', 's')
            for j, task in enumerate(res['tasks']):
                y = top + 22 + j * lane
                text(x0 - 12, y + 4, task['task'].split('-')[0], 'c', 'end')
                svg.append(f'<line x1="{x0}" y1="{y}" x2="{x1}" y2="{y}" stroke="#cbd5e1" stroke-dasharray="3 4"/>')
                prev = x0
                for d in task['deliveries']:
                    x = x0 + d['time_min'] * sx
                    color = '#15803d' if task['full_min'] is not None and d['time_min'] == task['full_min'] else '#2563eb'
                    svg.append(f'<rect x="{x - 34}" y="{y - 11}" width="68" height="22" rx="11" fill="{color}"/>')
                    text(x, y + 4.5, f'+{d["quantity"]} koli', 'w', 'middle')
                    prev = x
                rest = task['requested'] - task['delivered']
                if not task['deliveries'] and task['on_vehicle']:
                    text(x0 + 6, y + 4.5, f'{", ".join(task["vehicles"])} hedefe ulaşamadı: {task["on_vehicle"]} koli araçta', 's')
                elif not task['deliveries']:
                    text(x0 + 6, y + 4.5, f'Araç yok: {task["requested"]} koli bekliyor', 's')
                elif rest:
                    where = 'araçta' if task['on_vehicle'] else 'atanmamış'
                    text(prev + 44, y + 4.5, f'Kalan {rest} koli ({where})', 's')
            top += h + 6
        for t in range(0, tmax + 1, 2):
            x = x0 + t * sx
            text(x, top + 14, f'{t} dk', 's', 'middle')
        top += 50
    text(20, height - 14, 'Mavi: kısmi teslimat · Yeşil: bu teslimatla talep tamamlandı · Yatay eksen: simülasyon dakikası.', 's')
    svg.append('</svg>')
    return '\n'.join(svg) + '\n'


def main(argv=None):
    safe_console()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--output', type=Path, default=ROOT / 'output/hafta8')
    parser.add_argument('--repeats', type=int, default=15)
    parser.add_argument('--skip-timing', action='store_true')
    args = parser.parse_args(argv)
    args.output.mkdir(parents=True, exist_ok=True)
    result = experiments()
    (args.output / 'sonuclar.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (args.output / 'kismi_teslimat.svg').write_text(draw(result), encoding='utf-8')
    for e in result['experiments']:
        print(f'{e["id"]} | {e["title"]}')
        for cond, r in e['results'].items():
            log = r['logistics']
            print(f'   {r["label"]}: teslim {log["delivered"]}/{log["requested"]} | araçta {log["reserved"]} | '
                  f'atanmamış {log["unassigned"]} | yardım alan görev {r["logistics_tasks_with_aid"]}/{r["logistics_tasks_total"]} | '
                  f'tam karşılanan {r["logistics_tasks_full"]} | ort. ilk yardım {r["mean_first_aid_min"]} dk | '
                  f'araç {r["vehicles_used"]} | {r["total_distance_km"]} km')
    print('Koruma eşiği duyarlılığı (bölgesel):')
    for s in result['protect_ratio_sweep']:
        print(f'   {s["protect_ratio"]}: teslim {s["delivered"]} | yardım alan {s["logistics_tasks_with_aid"]} | tam {s["logistics_tasks_full"]}')
    if not args.skip_timing:
        m = measurements(args.repeats)
        (args.output / 'olcumler.json').write_text(json.dumps(m, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        s = m['summary']
        print(f'A*/Dijkstra: {s["reachable"]}/{s["queries"]} sorgu | düğüm ort. {s["dijkstra_nodes_mean"]} → {s["astar_nodes_mean"]} '
              f'(%{s["node_reduction_pct"]} az) | medyan {s["dijkstra_ms_median"]} ms → {s["astar_ms_median"]} ms')
    print(f'Çıktılar: {args.output}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
