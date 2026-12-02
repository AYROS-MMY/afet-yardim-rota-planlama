"""Açgözlü atama ile optimal eşleştirmenin karşılaştırılması (optimuma uzaklık).

Aynı kurallar: araç başına tek görev, hizmet türü eşleşmesi, kapasite, müsaitlik,
erişim, bölünmez talep. Optimal çözüm Macar yöntemiyle kesindir.

Çıktı: output/eniyi/karsilastirma.json (yayımlanan: docs/deneyler/eniyi_karsilastirma.json)
"""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ayros.assignment import PartialPolicy, assign_vehicles, load_dispatch
from ayros.console import safe_console
from ayros.eniyi import optimal_assignment, summarize
from ayros.scenario import load_scenario

FLEETS = {'9_arac': 'data/gorev_senaryosu.json', '12_arac': 'data/gorev_senaryosu_12_arac.json'}


def _pairs(entries):
    """Kısmi teslimat parçalarını görev başına birleştir (ilk araç, karşılanan miktar)."""
    out = {}
    for e in entries:
        task, carried = e.task, (e.demand if e.vehicle else 0)
        current = out.get(task.id)
        if current is None:
            out[task.id] = [task, e.vehicle, e.route.cost_min if e.vehicle else None, carried]
        else:
            current[3] += carried
            if current[1] is None and e.vehicle:
                current[1], current[2] = e.vehicle, e.route.cost_min
    return out


def compare():
    graph = load_scenario(ROOT / 'data/bolgesel_ag.json').graph
    result = {'schema_version': 1, 'ag': 'data/bolgesel_ag.json',
              'kurallar': 'Araç başına tek görev, tür eşleşmesi, kapasite, müsaitlik, erişim; talep bölünmez '
                          '(kısmi teslimat satırı hariç). Optimal = Macar yöntemi, kesin çözüm.',
              'filolar': {}}
    for key, path in FLEETS.items():
        fleet = load_dispatch(ROOT / path, graph)
        rows = {}
        greedy = [(e.task, e.vehicle, e.route.cost_min if e.vehicle else None) for e in assign_vehicles(graph, fleet)]
        rows['acgozlu'] = summarize(greedy)
        for objective in ('koli', 'oncelik'):
            optimal = optimal_assignment(graph, fleet, objective=objective)
            rows[f'optimal_{objective}'] = summarize([(e.task, e.vehicle, e.time_min) for e in optimal])
        partial = _pairs(assign_vehicles(graph, fleet, partial=PartialPolicy(True, 0.5)))
        summary = summarize([(t, v, s) for t, v, s, _ in partial.values()])
        summary['planlanan_koli'] = sum(c for t, _, _, c in partial.values() if t.service == 'logistics')
        log = [(t, c) for t, _, _, c in partial.values() if t.service == 'logistics']
        summary['aciliyet_agirlikli_kapsama_yuzde'] = round(
            100 * sum(t.urgency * c for t, c in log) / sum(t.urgency * t.quantity for t, _ in log), 1)
        summary['not'] = ('Kısmi teslimatta bir görev birden fazla araçla karşılanabilir; atanan görev en az bir araç alan '
                          'görevdir; kapsama taşınan miktarla hesaplanır. Bölünmez optimum bu satır için üst sınır değildir.')
        rows['kismi_koruma'] = summary
        best = rows['optimal_koli']['planlanan_koli']
        for row in rows.values():
            row['optimuma_oran_yuzde'] = round(100 * row['planlanan_koli'] / best, 1)
        result['filolar'][key] = {'dosya': path, 'yontemler': rows}
    return result


def main(argv=None):
    safe_console()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--output', type=Path, default=ROOT / 'output/eniyi')
    args = parser.parse_args(argv)
    result = compare()
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / 'karsilastirma.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    labels = {'acgozlu': 'Açgözlü', 'optimal_koli': 'Optimal (koli)', 'optimal_oncelik': 'Optimal (aciliyet × koli)',
              'kismi_koruma': 'Kısmi + koruma 0,5'}
    for key, fleet in result['filolar'].items():
        print(f'{key.replace("_", " ")}:')
        for name, r in fleet['yontemler'].items():
            print(f'   {labels[name]:<26} görev {r["atanan_gorev"]}/{r["toplam_gorev"]} | koli {r["planlanan_koli"]}/{r["toplam_koli"]} '
                  f'(optimumun %{r["optimuma_oran_yuzde"]}) | aciliyet ağırlıklı kapsama %{r["aciliyet_agirlikli_kapsama_yuzde"]} | '
                  f'ort. varış {r["ortalama_varis_dk"]} dk')
    print(f'Çıktı: {args.output / "karsilastirma.json"}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
