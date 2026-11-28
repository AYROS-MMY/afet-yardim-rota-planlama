"""8. hafta: kontrollü kısmi teslimat ve büyük araç koruma kuralı."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from ayros.assignment import PartialPolicy, assign_vehicles, load_dispatch
from ayros.model import ValidationError
from ayros.scenario import load_scenario
from ayros.simulate import load_events
from ayros.simulation import Simulation

ROOT = Path(__file__).resolve().parents[1]
OFF, ON, PROTECT = PartialPolicy(), PartialPolicy(True), PartialPolicy(True, 0.5)


def run(sim, events=None):
    events = dict(events or {})
    for _ in range(1000):
        state = sim.snapshot()
        for task in state['tasks']:
            done = task['delivered'] if task['service'] == 'logistics' else int(task['team_arrived'])
            assert done + task['reserved'] + task['unassigned'] == task['requested'], task
            assert task['reserved'] >= 0 and task['unassigned'] >= 0
        if state['step'] in events:
            state = sim.change_roads(events.pop(state['step']))
        if not state['can_advance']:
            return state
        sim.step()
    raise AssertionError('Simülasyon bitmedi')


def deliveries(state):
    return [(e['time_min'], e['vehicle_id'], e['quantity']) for e in state['events']
            if e['kind'] in ('delivered', 'partially_delivered')]


class PartialPolicyTests(unittest.TestCase):
    def test_policy_validation(self):
        for bad in (dict(enabled=1), dict(enabled=True, protect_ratio=1), dict(enabled=True, protect_ratio=-0.1),
                    dict(enabled=False, protect_ratio=0.5), dict(enabled=True, protect_ratio=True),
                    dict(enabled=True, protect_ratio='0.5')):
            with self.assertRaises(ValidationError, msg=bad):
                PartialPolicy(**bad)
        with self.assertRaises(ValidationError):
            graph = load_scenario(ROOT / 'data/hafta8_kismi_ag.json').graph
            assign_vehicles(graph, load_dispatch(ROOT / 'data/hafta8_tek_bolge.json', graph), partial={'enabled': True})


class SmallVsLargeVehicleTests(unittest.TestCase):
    """100 koli ihtiyaç: yakında 80, uzakta 120 kapasiteli araç."""

    def setUp(self):
        self.graph = load_scenario(ROOT / 'data/hafta8_kismi_ag.json').graph
        self.fleet = load_dispatch(ROOT / 'data/hafta8_tek_bolge.json', self.graph)

    def test_without_partial_far_large_vehicle_carries_everything(self):
        final = run(Simulation(self.graph, self.fleet, partial=OFF))
        self.assertEqual(deliveries(final), [(10, 'V-UZAK', 100)])
        idle = {v['id']: v['status'] for v in final['vehicles']}
        self.assertEqual(idle['V-YAKIN'], 'idle')

    def test_partial_brings_first_aid_earlier_without_changing_full_time(self):
        entries = assign_vehicles(self.graph, self.fleet, partial=ON)
        self.assertEqual([(e.vehicle.id, e.demand, e.part) for e in entries], [('V-YAKIN', 80, 1), ('V-UZAK', 20, 2)])
        self.assertEqual({e.rank for e in entries}, {1})
        final = run(Simulation(self.graph, self.fleet, partial=ON))
        self.assertEqual(deliveries(final), [(2, 'V-YAKIN', 80), (10, 'V-UZAK', 20)])
        self.assertEqual(final['tasks'][0]['status'], 'delivered')
        self.assertEqual(final['tasks'][0]['vehicle_ids'], ['V-YAKIN', 'V-UZAK'])
        kinds = [e['kind'] for e in final['events'] if e['kind'] in ('delivered', 'partially_delivered')]
        self.assertEqual(kinds, ['partially_delivered', 'delivered'])

    def test_intermediate_state_separates_delivered_reserved_and_open(self):
        sim = Simulation(self.graph, self.fleet, partial=ON)
        state = sim.step()
        self.assertEqual(state['time_min'], 2)
        self.assertEqual(state['logistics'], dict(requested=100, delivered=80, reserved=20, unassigned=0, remaining=20))
        self.assertEqual(state['tasks'][0]['status'], 'partially_delivered')

    def test_protection_counterexample_leaves_residual_open_when_no_one_else_needs_the_truck(self):
        final = run(Simulation(self.graph, self.fleet, partial=PROTECT))
        self.assertEqual(deliveries(final), [(2, 'V-YAKIN', 80)])
        task = final['tasks'][0]
        self.assertEqual((task['delivered'], task['unassigned'], task['reason']), (80, 20, 'protected_large_vehicle'))
        self.assertEqual(task['status'], 'partially_delivered')

    def test_low_threshold_does_not_protect(self):
        final = run(Simulation(self.graph, self.fleet, partial=PartialPolicy(True, 0.1)))
        self.assertEqual(final['logistics']['delivered'], 100)


class SharedLargeVehicleTests(unittest.TestCase):
    """İki bölge (100 ve 110 koli) aynı 120'lik aracı ister."""

    def setUp(self):
        self.graph = load_scenario(ROOT / 'data/hafta8_kismi_ag.json').graph
        self.fleet = load_dispatch(ROOT / 'data/hafta8_iki_bolge.json', self.graph)

    def test_three_conditions(self):
        off = run(Simulation(self.graph, self.fleet, partial=OFF))
        on = run(Simulation(self.graph, self.fleet, partial=ON))
        protect = run(Simulation(self.graph, self.fleet, partial=PROTECT))
        self.assertEqual([s['logistics']['delivered'] for s in (off, on, protect)], [100, 100, 190])
        reasons = {t['id']: t['reason'] for t in off['tasks']}
        self.assertEqual(reasons['B-L'], 'insufficient_capacity')
        self.assertEqual({t['id']: t['reason'] for t in on['tasks']}['B-L'], 'no_available_vehicle')
        self.assertEqual(deliveries(protect), [(2, 'V-YAKIN', 80), (3, 'V-UZAK', 110)])
        a = next(t for t in protect['tasks'] if t['id'] == 'A-L')
        self.assertEqual((a['delivered'], a['unassigned']), (80, 20))

    def test_vehicle_used_once_and_loads_within_capacity(self):
        for policy in (ON, PROTECT):
            entries = assign_vehicles(self.graph, self.fleet, partial=policy)
            used = [e.vehicle.id for e in entries if e.vehicle]
            self.assertEqual(len(used), len(set(used)))
            for e in entries:
                if e.vehicle:
                    self.assertLessEqual(e.demand, e.vehicle.capacity)
            totals = {}
            for e in entries:
                totals[e.task.id] = totals.get(e.task.id, 0) + e.demand
            self.assertEqual(totals, {'A-L': 100, 'B-L': 110})


class PartialThenRoadEventTests(unittest.TestCase):
    def setUp(self):
        self.graph = load_scenario(ROOT / 'data/hafta8_kismi_ag.json').graph
        self.fleet = load_dispatch(ROOT / 'data/hafta8_tek_bolge.json', self.graph)

    def test_closure_after_first_delivery_reroutes_remaining_vehicle(self):
        events = load_events(ROOT / 'data/hafta8_kismi_sonra_kapanma.json', self.graph)
        final = run(Simulation(self.graph, self.fleet, partial=ON), events)
        self.assertEqual(deliveries(final), [(2, 'V-YAKIN', 80), (12, 'V-UZAK', 20)])
        change = next(e for e in final['events'] if e['kind'] == 'route_changed')
        self.assertEqual((change['vehicle_id'], change['node'], change['new_path']), ('V-UZAK', 'K', ['K', 'J', 'A']))

    def test_isolation_after_first_delivery_keeps_residual_on_vehicle(self):
        events = load_events(ROOT / 'data/hafta8_kismi_sonra_izolasyon.json', self.graph)
        final = run(Simulation(self.graph, self.fleet, partial=ON), events)
        task = final['tasks'][0]
        self.assertEqual((task['delivered'], task['reserved'], task['unassigned']), (80, 20, 0))
        self.assertEqual((task['status'], task['reason']), ('partially_delivered', 'no_route_from_current_node'))
        far = next(v for v in final['vehicles'] if v['id'] == 'V-UZAK')
        self.assertEqual((far['status'], far['node'], far['load']), ('blocked', 'K', 20))


class RegionalPartialTests(unittest.TestCase):
    def setUp(self):
        self.graph = load_scenario(ROOT / 'data/bolgesel_ag.json').graph
        self.fleet = load_dispatch(ROOT / 'data/gorev_senaryosu_12_arac.json', self.graph)

    def test_default_matches_week_six_plan(self):
        default = assign_vehicles(self.graph, self.fleet)
        explicit_off = assign_vehicles(self.graph, self.fleet, partial=OFF)
        key = lambda es: [(e.rank, e.need.node.id, e.service, e.demand, e.status, e.vehicle,
                           e.route.path if e.route else None, e.part) for e in es]
        self.assertEqual(key(default), key(explicit_off))
        self.assertEqual(sum(e.demand for e in default if e.vehicle and e.service == 'logistics'), 455)

    def test_partial_accounting_holds_and_teams_are_not_split(self):
        for policy in (ON, PROTECT):
            entries = assign_vehicles(self.graph, self.fleet, partial=policy)
            for e in entries:
                if e.service != 'logistics':
                    self.assertEqual(e.part, 1)
            final = run(Simulation(self.graph, self.fleet, partial=policy))
            log = final['logistics']
            self.assertEqual(log['requested'], 930)
            self.assertEqual(log['delivered'] + log['reserved'] + log['unassigned'], 930)
            self.assertEqual(log['delivered'], sum(q for _, _, q in deliveries(final)))
            # Her araç en fazla bir kez teslim eder.
            delivered_by = [e['vehicle_id'] for e in final['events'] if e['kind'] in ('delivered', 'partially_delivered')]
            self.assertEqual(len(delivered_by), len(set(delivered_by)))

    def test_cli_partial_flags(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / 'kismi.json'
            env = dict(os.environ, PYTHONIOENCODING='utf-8')
            result = subprocess.run([sys.executable, '-m', 'ayros.simulate', '--partial', '--protect-ratio', '0.5',
                                     '--json', str(out)], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('kısmi teslimat + koruma 0.5', result.stdout)
            payload = json.loads(out.read_text(encoding='utf-8'))
            self.assertEqual(payload['partial'], {'enabled': True, 'protect_ratio': 0.5})
            bad = subprocess.run([sys.executable, '-m', 'ayros.simulate', '--protect-ratio', '0.5'],
                                 cwd=ROOT, capture_output=True, text=True, encoding='utf-8', env=env)
            self.assertEqual(bad.returncode, 1)
            self.assertIn('Büyük araç koruması', bad.stderr)


if __name__ == '__main__':
    unittest.main()
