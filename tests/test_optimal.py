"""9. hafta: optimal eşleştirme (Macar yöntemi) ve dayanıklılık deneyi."""

from contextlib import redirect_stdout
from itertools import permutations
import io
import json
from pathlib import Path
import random
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ayros.assignment import DispatchInput, PartialPolicy, assign_vehicles, load_dispatch  # noqa: E402
from ayros.eniyi import optimal_assignment  # noqa: E402
from ayros.macar import hungarian_max  # noqa: E402
from ayros.model import ValidationError  # noqa: E402
from ayros.oturum import SimulationSession  # noqa: E402
from ayros.scenario import load_scenario  # noqa: E402
from ayros.simulate import main as simulate_main  # noqa: E402
from ayros.simulation import Simulation  # noqa: E402
from scripts.compare_optimal import compare  # noqa: E402
from scripts.run_robustness import POLICIES, _sign_test, draw, experiment  # noqa: E402


def brute_force(weights):
    rows, cols = len(weights), len(weights[0])
    best = 0.0
    slots = list(range(cols)) + [None] * rows
    for choice in set(permutations(slots, rows)):
        total = 0.0
        for i, j in enumerate(choice):
            if j is not None:
                if weights[i][j] is None:
                    break
                total += weights[i][j]
        else:
            best = max(best, total)
    return best


def value(weights, match):
    return sum(weights[i][j] for i, j in enumerate(match) if j is not None)


class HungarianTests(unittest.TestCase):
    def test_matches_brute_force_on_random_matrices(self):
        rng = random.Random(9)
        for _ in range(250):
            rows, cols = rng.randint(1, 5), rng.randint(1, 5)
            weights = [[None if rng.random() < 0.3 else rng.randint(1, 30) for _ in range(cols)] for _ in range(rows)]
            match = hungarian_max(weights)
            used = [j for j in match if j is not None]
            self.assertEqual(len(used), len(set(used)))
            for i, j in enumerate(match):
                if j is not None:
                    self.assertIsNotNone(weights[i][j])
            self.assertAlmostEqual(value(weights, match), brute_force(weights), msg=weights)

    def test_edge_cases_and_validation(self):
        self.assertEqual(hungarian_max([]), [])
        self.assertEqual(hungarian_max([[None, None]]), [None])
        self.assertEqual(hungarian_max([[5], [7]]), [None, 0])
        for bad in ([[1, 2], [3]], [[0]], [[-1]]):
            with self.assertRaises(ValidationError):
                hungarian_max(bad)


class OptimalMethodTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = load_scenario(ROOT / 'data/bolgesel_ag.json').graph
        cls.fleet = load_dispatch(ROOT / 'data/gorev_senaryosu_12_arac.json', cls.graph)

    def check_rules(self, entries, fleet):
        used = [e.vehicle.id for e in entries if e.vehicle]
        self.assertEqual(len(used), len(set(used)))
        for e in entries:
            if e.vehicle:
                self.assertEqual(e.vehicle.service, e.service)
                self.assertTrue(e.vehicle.available)
                self.assertGreaterEqual(e.vehicle.capacity, e.demand)
                self.assertTrue(e.route.found)

    def objective(self, entries):
        return sum(e.task.urgency * e.demand for e in entries if e.vehicle)

    def test_regional_optimum(self):
        entries = assign_vehicles(self.graph, self.fleet, method='optimal')
        self.check_rules(entries, self.fleet)
        self.assertEqual(sum(e.demand for e in entries if e.vehicle and e.service == 'logistics'), 565)
        self.assertEqual(sum(e.vehicle is not None for e in entries), 11)
        self.assertTrue(all(e.vehicle for e in entries if e.task.urgency == 5 and e.status != 'unreachable'))
        reasons = {e.task.id: e.status for e in entries if not e.vehicle}
        self.assertEqual(reasons['A11-L'], 'insufficient_capacity')
        self.assertEqual(reasons['A12-L'], 'unreachable')
        self.assertIn('not_selected_by_optimum', reasons.values())
        greedy = assign_vehicles(self.graph, self.fleet)
        self.assertEqual([e.rank for e in entries], [e.rank for e in greedy])

    def test_never_worse_than_greedy_on_random_fleets(self):
        rng = random.Random(42)
        for _ in range(25):
            vehicles = tuple(v.__class__(v.id, v.center,
                                         rng.choice([30, 50, 80, 120, 200]) if v.service == 'logistics' else 1,
                                         rng.random() < 0.85, v.service) for v in self.fleet.vehicles)
            fleet = DispatchInput(vehicles, {}, self.fleet.tasks)
            greedy = assign_vehicles(self.graph, fleet)
            optimal = assign_vehicles(self.graph, fleet, method='optimal')
            self.check_rules(optimal, fleet)
            self.assertGreaterEqual(self.objective(optimal), self.objective(greedy))

    def test_evaluation_module_agrees(self):
        for objective in ('koli', 'oncelik'):
            entries = optimal_assignment(self.graph, self.fleet, objective=objective)
            self.assertEqual(sum(e.task.quantity for e in entries if e.vehicle and e.task.service == 'logistics'), 565)
        with self.assertRaises(ValidationError):
            optimal_assignment(self.graph, self.fleet, objective='hız')

    def test_invalid_combinations(self):
        with self.assertRaises(ValidationError):
            assign_vehicles(self.graph, self.fleet, method='rastgele')
        with self.assertRaises(ValidationError):
            assign_vehicles(self.graph, self.fleet, method='optimal', partial=PartialPolicy(True))
        with self.assertRaises(ValidationError):
            SimulationSession('kismi_teslimat', method='optimal', partial=True)

    def test_simulation_cli_and_session(self):
        sim = Simulation(self.graph, self.fleet, method='optimal')
        state = sim.snapshot()
        while state['can_advance']:
            state = sim.step()
        self.assertEqual(state['logistics']['delivered'], 565)
        session = SimulationSession('optimal')
        self.assertEqual(session.state()['method'], 'optimal')
        self.assertEqual(session.run_to_end(), state)
        self.assertEqual(SimulationSession('kismi_teslimat', method='optimal').partial.enabled, False)
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / 'o.json'
            with redirect_stdout(io.StringIO()) as buffer:
                self.assertEqual(simulate_main(['--method', 'optimal', '--json', str(out)]), 0)
            self.assertIn('optimal eşleştirme', buffer.getvalue())
            payload = json.loads(out.read_text(encoding='utf-8'))
            self.assertEqual(payload['method'], 'optimal')
            self.assertEqual(payload['final']['logistics']['delivered'], 565)

    def test_published_comparison(self):
        published = json.loads((ROOT / 'docs/deneyler/eniyi_karsilastirma.json').read_text(encoding='utf-8'))
        self.assertEqual(json.loads(json.dumps(compare())), published)
        rows = published['filolar']['12_arac']['yontemler']
        self.assertEqual([rows[k]['planlanan_koli'] for k in ('acgozlu', 'optimal_koli', 'kismi_koruma')], [455, 565, 520])
        self.assertEqual(rows['acgozlu']['optimuma_oran_yuzde'], 80.5)


class RobustnessTests(unittest.TestCase):
    def test_first_seeds_match_published_record(self):
        published = json.loads((ROOT / 'docs/deneyler/dayaniklilik_sonuclar.json').read_text(encoding='utf-8'))
        fresh = json.loads(json.dumps(experiment(seeds=2)))
        self.assertEqual(fresh['kapanmasiz'], published['kapanmasiz'])
        self.assertEqual(fresh['kapatilabilir_yol_sayisi'], published['kapatilabilir_yol_sayisi'])
        expected = [r for r in published['kosular'] if r['tohum'] < 2]
        self.assertEqual(fresh['kosular'], expected)
        self.assertEqual(draw(published), (ROOT / 'docs/dayaniklilik.svg').read_text(encoding='utf-8'))

    def test_summary_consistency(self):
        published = json.loads((ROOT / 'docs/deneyler/dayaniklilik_sonuclar.json').read_text(encoding='utf-8'))
        self.assertEqual(published['tohum_sayisi'], 100)
        for row in published['ozet']:
            runs = [r for r in published['kosular'] if r['k'] == row['k']]
            self.assertEqual(len(runs), 100)
            for p in POLICIES:
                mean = sum(r[p]['teslim_koli'] for r in runs) / 100
                self.assertAlmostEqual(row['politikalar'][p]['teslim_koli']['ortalama'], round(mean, 3))
                lo, hi = row['politikalar'][p]['teslim_koli']['ga95']
                self.assertLessEqual(lo, mean)
                self.assertGreaterEqual(hi, mean)
            for r in runs:
                self.assertEqual(len(r['kapanan_yollar']), row['k'])
                self.assertEqual(len(set(r['kapanan_yollar'])), row['k'])

    def test_sign_test(self):
        self.assertEqual(_sign_test(0, 0), 1.0)
        self.assertEqual(_sign_test(5, 5), 1.0)
        self.assertAlmostEqual(_sign_test(10, 0), 2 / 1024, places=6)
        self.assertAlmostEqual(_sign_test(9, 1), 2 * 11 / 1024, places=6)


if __name__ == '__main__':
    unittest.main()
