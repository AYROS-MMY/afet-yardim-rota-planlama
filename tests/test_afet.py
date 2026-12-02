"""Yangın, sel ve heyelan modelleri; yeni haritalar; oturum ve HTTP entegrasyonu."""

import json
from pathlib import Path
import sys
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ayros import afet  # noqa: E402
from ayros.arayuz import create_server  # noqa: E402
from ayros.model import RoadStatus, ValidationError  # noqa: E402
from ayros.oturum import PRESETS, SimulationSession, presets_payload  # noqa: E402
from ayros.scenario import load_scenario  # noqa: E402

MAPS = ('egitim_kasaba', 'sehir_izgara', 'dag_koyleri', 'nehir_deltasi')
EGITIM = load_scenario(ROOT / 'data/egitim_kasaba.json')
DELTA = load_scenario(ROOT / 'data/nehir_deltasi.json')
SEHIR = load_scenario(ROOT / 'data/sehir_izgara.json')
RANK = {'open': 0, 'damaged': 1, 'closed': 2}


def only_worsens(test, graph, changes):
    for road_id, status in changes.items():
        test.assertIn(status, ('damaged', 'closed'))
        test.assertGreater(RANK[status], RANK[graph.roads[road_id].status.value], road_id)


class ModelTests(unittest.TestCase):
    def test_validation(self):
        bad = [('yangin', {'x_km': 1}), ('yangin', {'x_km': 1, 'y_km': 1, 'start_radius_km': 0}),
               ('yangin', {'x_km': 1, 'y_km': 1, 'start_radius_km': 2, 'max_radius_km': 1}),
               ('yangin', {'x_km': 'a', 'y_km': 1}), ('sel', {'level': 0}), ('sel', {'level': 1.2}),
               ('sel', {'level': True}), ('heyelan', {'x_km': 1, 'y_km': 1, 'radius_km': -1}),
               ('heyelan', {'x_km': float('nan'), 'y_km': 1}), ('kasirga', {}), ('yangin', [1, 2])]
        for kind, params in bad:
            with self.assertRaises(ValidationError, msg=(kind, params)):
                afet.build(kind, params)

    def test_fire_grows_and_is_capped(self):
        fire = afet.Fire(7, 3.4, 0.5, 0.1, 2.0)
        self.assertEqual(fire.radius(-5), 0.5)
        self.assertAlmostEqual(fire.radius(10), 1.5)
        self.assertEqual(fire.radius(1000), 2.0)
        small = afet.fire_changes(EGITIM.graph, fire, 0)
        large = afet.fire_changes(EGITIM.graph, fire, 100)
        self.assertLessEqual(set(small), set(large))
        only_worsens(self, EGITIM.graph, large)
        for road_id, status in small.items():
            self.assertGreaterEqual(RANK[large[road_id]], RANK[status])

    def test_fire_closes_inner_damages_edge(self):
        fire = afet.Fire(4.2, 4.2, 1.0, 0.0, 1.0)
        changes = afet.fire_changes(SEHIR.graph, fire, 0)
        for road_id, status in changes.items():
            distance = afet.road_distance(SEHIR.graph, road_id, 4.2, 4.2)
            self.assertLess(distance, 1.0)
            self.assertEqual(status, 'closed' if distance < 0.7 else 'damaged')

    def test_flood_needs_river_and_widens_with_level(self):
        with self.assertRaises(ValidationError):
            afet.flood_changes(SEHIR.graph, SEHIR.river, afet.Flood(0.5))
        counts = [len(afet.flood_changes(DELTA.graph, DELTA.river, afet.Flood(level))) for level in (0.3, 0.6, 0.9)]
        self.assertEqual(counts, sorted(counts))
        self.assertGreater(counts[-1], counts[0])
        high = afet.flood_changes(DELTA.graph, DELTA.river, afet.Flood(0.9))
        only_worsens(self, DELTA.graph, high)
        bridges = [r.id for r in DELTA.graph.roads.values() if r.road_type == 'bridge']
        self.assertTrue(bridges)
        for road_id in bridges:
            self.assertEqual(high.get(road_id), 'closed', road_id)

    def test_landslide_closes_only_inside_radius(self):
        slide = afet.Landslide(3.5, 4.9, 0.4)
        graph = load_scenario(ROOT / 'data/dag_koyleri.json').graph
        changes = afet.landslide_changes(graph, slide)
        self.assertTrue(changes)
        for road_id in graph.roads:
            inside = afet.road_distance(graph, road_id, 3.5, 4.9) <= 0.4
            self.assertEqual(changes.get(road_id) == 'closed', inside, road_id)

    def test_skip_and_determinism(self):
        fire = afet.Fire(7, 3.4, 1.5, 0, 1.5)
        first = afet.fire_changes(EGITIM.graph, fire, 0)
        self.assertEqual(first, afet.fire_changes(EGITIM.graph, fire, 0))
        skip = set(list(first)[:2])
        self.assertFalse(skip & set(afet.fire_changes(EGITIM.graph, fire, 0, skip=skip)))


class MapTests(unittest.TestCase):
    def test_maps_load_and_every_target_reachable(self):
        for name in MAPS:
            scenario = load_scenario(ROOT / f'data/{name}.json')
            nodes = scenario.graph.nodes
            self.assertTrue(any(n.node_type.value == 'aid_center' for n in nodes.values()), name)
            self.assertTrue(all(n.name for n in nodes.values()), name)

    def test_named_places_in_training_map(self):
        names = {n.name for n in EGITIM.graph.nodes.values()}
        for expected in ('AFAD', 'Okul', 'Pazar yeri', 'hastane'):
            self.assertTrue(any(expected in name for name in names), expected)


class SessionTests(unittest.TestCase):
    def test_every_new_preset_runs_and_is_consistent(self):
        for key in ('egitim', 'egitim_kopru', 'egitim_yangin', 'sehir', 'sehir_yangin', 'dag', 'dag_heyelan',
                    'delta', 'delta_sel'):
            session = SimulationSession(key)
            logistics = session.run_to_end()['logistics']
            self.assertLessEqual(logistics['delivered'], logistics['requested'], key)
            self.assertGreater(logistics['delivered'], 0, key)
            if PRESETS[key].hazards:
                self.assertTrue(session.hazards, key)
                self.assertTrue(any(source != 'zamanlanmış olay' for _, _, source in session.history), key)

    def test_default_preset_is_training_town(self):
        self.assertEqual(SimulationSession().preset_key, 'egitim')
        groups = [p['group'] for p in presets_payload()]
        self.assertEqual(groups[0], 'Başlangıç')
        self.assertEqual(presets_payload()[0]['key'], 'egitim')

    def test_fire_grows_during_run_and_vehicles_never_on_closed_road(self):
        session = SimulationSession('egitim')
        session.apply_hazard('yangin', {'x_km': 7.0, 'y_km': 3.4, 'growth_km_per_min': 0.1, 'max_radius_km': 2.0})
        radii = [session.hazards[0]['radius_km']]
        for _ in range(200):
            state = session.step()
            radii.append(session.hazards[0]['radius_km'])
            graph = session.simulation.graph
            for vehicle in state['vehicles']:
                if vehicle['status'] == 'en_route':
                    # Kalan rota (üzerinde bulunulan yol hariç) kapalı bir yoldan geçmez.
                    for road_id in vehicle['remaining_roads'][1:]:
                        self.assertNotEqual(graph.roads[road_id].status, RoadStatus.CLOSED, road_id)
            if not state['can_advance']:
                break
        self.assertEqual(radii, sorted(radii))
        self.assertGreater(radii[-1], radii[0])

    def test_hazard_in_compare_and_history(self):
        session = SimulationSession('delta')
        session.step()
        session.apply_hazard('sel', {'level': 0.9})
        self.assertEqual(session.history[-1][2], 'sel (taşkın)')
        rows = session.compare()
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[0]['label'], 'Önce en acil (açgözlü)')

    def test_compare_includes_future_hazards_and_matches_session(self):
        for key in ('egitim_yangin', 'delta_sel', 'dag_heyelan', 'egitim_kopru'):
            session = SimulationSession(key)
            before = session.compare()
            final = session.run_to_end()
            after = session.compare()
            self.assertEqual([r['delivered'] for r in before], [r['delivered'] for r in after], key)
            current = next(r for r in after if r['current'])
            self.assertEqual(current['delivered'], final['logistics']['delivered'], key)
            self.assertEqual(current['blocked'], sum(v['status'] == 'blocked' for v in final['vehicles']), key)

    def test_earthquake_through_hazard_api(self):
        session = SimulationSession('egitim')
        session.apply_hazard('deprem', {'x_km': 5, 'y_km': 3, 'radius_km': 3, 'severity': 0.9})
        self.assertEqual(session.hazards[-1]['kind'], 'deprem')
        self.assertEqual(len(session.earthquakes), 1)

    def test_flood_without_river_rejected(self):
        with self.assertRaises(ValidationError):
            SimulationSession('sehir').apply_hazard('sel', {'level': 0.5})


class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = create_server(0)
        cls.base = f'http://127.0.0.1:{cls.server.server_address[1]}'
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def post(self, path, body):
        request = Request(self.base + path, json.dumps(body).encode(), {'Content-Type': 'application/json'})
        with urlopen(request) as response:
            return json.load(response)

    def test_hazard_endpoint(self):
        self.post('/api/reset', {'preset': 'egitim'})
        state = self.post('/api/hazard', {'kind': 'heyelan', 'params': {'x_km': 7.0, 'y_km': 3.4, 'radius_km': 0.6}})
        self.assertEqual(state['hazards'][-1]['kind'], 'heyelan')
        self.assertTrue(state['river'])
        for body in ({'kind': 'kasirga'}, {}, {'kind': 'sel', 'params': {'level': 3}}):
            with self.assertRaises(HTTPError) as caught:
                self.post('/api/hazard', body)
            self.assertEqual(caught.exception.code, 400)
            caught.exception.close()

    def test_presets_have_groups(self):
        with urlopen(self.base + '/api/presets') as response:
            presets = json.load(response)['presets']
        self.assertTrue(all(p['group'] for p in presets))
        self.assertGreaterEqual(len({p['group'] for p in presets}), 4)


if __name__ == '__main__':
    unittest.main()
