"""9. hafta: deprem merkezli hasar modeli, arayüz deprem modu ve yöntem karşılaştırması."""

import json
from pathlib import Path
import sys
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ayros.arayuz import create_server  # noqa: E402
from ayros.deprem import Earthquake, _segment_distance, earthquake_changes, road_distance  # noqa: E402
from ayros.model import RoadStatus, ValidationError  # noqa: E402
from ayros.oturum import SimulationSession  # noqa: E402
from ayros.scenario import load_scenario  # noqa: E402
from scripts.run_earthquake import draw, experiment  # noqa: E402

GRAPH = load_scenario(ROOT / 'data/bolgesel_ag.json').graph


class EarthquakeModelTests(unittest.TestCase):
    def test_validation(self):
        for bad in (dict(x_km='a', y_km=1), dict(x_km=1, y_km=1, radius_km=0), dict(x_km=1, y_km=1, radius_km=60),
                    dict(x_km=1, y_km=1, severity=0), dict(x_km=1, y_km=1, severity=1.5),
                    dict(x_km=float('nan'), y_km=1), dict(x_km=1, y_km=1, seed=1.5), dict(x_km=True, y_km=1)):
            with self.assertRaises(ValidationError, msg=bad):
                Earthquake(**bad)
        with self.assertRaises(ValidationError):
            earthquake_changes(GRAPH, {'x_km': 1})

    def test_segment_distance(self):
        self.assertAlmostEqual(_segment_distance(0, 1, -1, 0, 1, 0), 1)
        self.assertAlmostEqual(_segment_distance(3, 4, 0, 0, 0, 0), 5)
        self.assertAlmostEqual(_segment_distance(5, 0, 0, 0, 2, 0), 3)

    def test_deterministic_local_and_only_worsening(self):
        quake = Earthquake(18, 8, 5, 0.8, 3)
        changes = earthquake_changes(GRAPH, quake)
        self.assertEqual(changes, earthquake_changes(GRAPH, quake))
        self.assertTrue(changes)
        for road_id, status in changes.items():
            self.assertLess(road_distance(GRAPH, road_id, 18, 8), 5)
            old = GRAPH.roads[road_id].status
            self.assertNotEqual(old, RoadStatus.CLOSED)
            if status == 'damaged':
                self.assertEqual(old, RoadStatus.OPEN)
        skip = set(list(changes)[:3])
        self.assertTrue(skip.isdisjoint(earthquake_changes(GRAPH, quake, skip=skip)))
        self.assertEqual(earthquake_changes(GRAPH, Earthquake(-40, -40, 5, 1.0, 0)), {})

    def test_stronger_quakes_close_more_roads_on_average(self):
        def closed(radius, severity):
            return sum(sum(v == 'closed' for v in earthquake_changes(GRAPH, Earthquake(12, 8, radius, severity, s)).values())
                       for s in range(30))
        self.assertLess(closed(4, 0.5), closed(4, 1.0))
        self.assertLess(closed(3, 0.8), closed(7, 0.8))


class SessionEarthquakeTests(unittest.TestCase):
    def test_occupied_roads_are_protected_and_recorded(self):
        session = SimulationSession('normal')
        state = session.step()
        occupied = {v['edge_id'] for v in state['vehicles'] if v['edge_id']}
        before = dict(state['roads'])
        state = session.apply_earthquake(18, 8, 5, 0.8)
        quake = session.earthquakes[-1]
        self.assertEqual(quake['protected_roads'], len(occupied))
        for road in occupied:
            self.assertEqual(state['roads'][road], before[road])
        changed = sum(before[r] != s for r, s in state['roads'].items())
        self.assertEqual(changed, quake['closed'] + quake['damaged'])
        self.assertEqual(session.history[-1][2], 'deprem')
        final = session.run_to_end()
        log = final['logistics']
        self.assertEqual(log['delivered'] + log['reserved'] + log['unassigned'], log['requested'])

    def test_compare_without_events(self):
        rows = SimulationSession('normal').compare()
        self.assertEqual([r['key'] for r in rows], ['acgozlu', 'optimal', 'kismi', 'kismi_koruma'])
        self.assertEqual([r['delivered'] for r in rows], [455, 565, 440, 520])
        self.assertEqual([r['current'] for r in rows], [True, False, False, False])

    def test_compare_replays_events_like_the_screen(self):
        for preset in ('kopru_kapanmasi', 'tum_kopruler_kapali'):
            session = SimulationSession(preset)
            final = session.run_to_end()
            current = next(r for r in session.compare() if r['current'])
            self.assertEqual((current['delivered'], current['blocked']),
                             (final['logistics']['delivered'], sum(v['status'] == 'blocked' for v in final['vehicles'])))
        session = SimulationSession('normal')
        session.step()
        session.apply_earthquake(18, 8, 7, 1.0)
        final = session.run_to_end()
        current = next(r for r in session.compare() if r['current'])
        self.assertEqual(current['delivered'], final['logistics']['delivered'])


class EarthquakeHttpTests(unittest.TestCase):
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
        request = Request(self.base + path, data=json.dumps(body).encode(), method='POST',
                          headers={'Content-Type': 'application/json'})
        try:
            with urlopen(request, timeout=30) as response:
                return response.status, json.loads(response.read())
        except HTTPError as error:
            return error.code, json.loads(error.read())

    def test_endpoints(self):
        self.post('/api/reset', {'preset': 'normal'})
        status, state = self.post('/api/earthquake', {'x_km': 18, 'y_km': 8, 'radius_km': 5, 'severity': 0.8})
        self.assertEqual(status, 200)
        self.assertEqual(len(state['earthquakes']), 1)
        self.assertEqual(self.post('/api/earthquake', {'x_km': 18})[0], 400)
        status, error = self.post('/api/earthquake', {'x_km': 18, 'y_km': 8, 'severity': 3})
        self.assertEqual(status, 400)
        self.assertIn('şiddeti', error['error'])
        status, result = self.post('/api/compare', {})
        self.assertEqual((status, len(result['rows']), result['events']), (200, 4, 1))


class EarthquakeExperimentTests(unittest.TestCase):
    def test_first_quakes_match_published_record(self):
        published = json.loads((ROOT / 'docs/deneyler/deprem_sonuclar.json').read_text(encoding='utf-8'))
        fresh = json.loads(json.dumps(experiment(quakes=2)))
        self.assertEqual(fresh['kapanmasiz'], published['kapanmasiz'])
        self.assertEqual(fresh['kosular'], [r for r in published['kosular'] if r['deprem'] < 2])
        self.assertEqual(draw(published), (ROOT / 'docs/deprem.svg').read_text(encoding='utf-8'))
        self.assertEqual(published['deprem_sayisi'], 100)
        severe = next(r for r in published['ozet'] if r['siddet'] == 'siddetli')
        self.assertGreater(severe['en_az_bir_hedef_ulasilamaz_yuzde'], 0)


if __name__ == '__main__':
    unittest.main()
