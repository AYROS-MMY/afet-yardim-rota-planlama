"""8. hafta deney kayıtları tekrar üretilebilir olmalı."""

import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.run_week8_experiments import draw, experiments, measurements  # noqa: E402


class Week8ExperimentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = json.loads(json.dumps(experiments()))
        cls.by_id = {e['id']: e['results'] for e in cls.result['experiments']}

    def test_published_records_match_fresh_run(self):
        published = json.loads((ROOT / 'docs/deneyler/hafta8_sonuclar.json').read_text(encoding='utf-8'))
        self.assertEqual(self.result, published)
        self.assertEqual(draw(self.result), (ROOT / 'docs/hafta8_kismi_teslimat.svg').read_text(encoding='utf-8'))

    def test_key_findings(self):
        d1 = self.by_id['D1']
        self.assertEqual([d1[c]['mean_first_aid_min'] for c in ('kapali', 'acik', 'koruma')], [10, 2, 2])
        self.assertEqual([d1[c]['logistics']['delivered'] for c in ('kapali', 'acik', 'koruma')], [100, 100, 80])
        d2 = self.by_id['D2']
        self.assertEqual([d2[c]['logistics']['delivered'] for c in ('kapali', 'acik', 'koruma')], [100, 100, 190])
        d3b = self.by_id['D3b']
        self.assertEqual((d3b['kapali']['logistics']['delivered'], d3b['kapali']['logistics']['reserved']), (0, 100))
        self.assertEqual((d3b['acik']['logistics']['delivered'], d3b['acik']['logistics']['reserved']), (80, 20))
        d4 = self.by_id['D4']
        self.assertEqual([d4[c]['logistics']['delivered'] for c in ('kapali', 'acik', 'koruma')], [455, 440, 520])
        self.assertEqual([d4[c]['logistics_tasks_with_aid'] for c in ('kapali', 'acik', 'koruma')], [7, 4, 6])
        sweep = [s['delivered'] for s in self.result['protect_ratio_sweep']]
        self.assertEqual(sweep, [440, 485, 520, 520])

    def test_search_node_counts_are_deterministic(self):
        fresh = measurements(1)
        published = json.loads((ROOT / 'docs/deneyler/hafta8_olcumler.json').read_text(encoding='utf-8'))
        strip = lambda rows: [{k: v for k, v in r.items() if not k.endswith('_ms')} for r in rows]
        self.assertEqual(strip(fresh['rows']), strip(published['rows']))
        self.assertEqual((fresh['summary']['reachable'], fresh['summary']['node_reduction_pct']), (33, 33.3))


if __name__ == '__main__':
    unittest.main()
