"""Kullanıcının arayüzde kurduğu senaryo (ayros/ozel.py) ve /api/custom."""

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
from ayros.model import ValidationError  # noqa: E402
from ayros.oturum import SimulationSession  # noqa: E402
from ayros.ozel import build_custom  # noqa: E402


def draft(**changes):
    base = {
        'name': 'Test',
        'nodes': [{'id': 'H1', 'type': 'hub', 'name': 'Depo', 'x': 0, 'y': 0},
                  {'id': 'K1', 'type': 'junction', 'x': 3, 'y': 0},
                  {'id': 'A1', 'type': 'area', 'name': 'Okul', 'x': 3, 'y': 4, 'urgency': 5, 'affected': 100,
                   'injured': 10, 'koli': 120, 'medical': True, 'rescue': False},
                  {'id': 'A2', 'type': 'area', 'x': 6, 'y': 0, 'urgency': 2, 'koli': 40}],
        'roads': [{'a': 'H1', 'b': 'K1', 'type': 'main'}, {'a': 'K1', 'b': 'A1', 'type': 'local'},
                  {'a': 'K1', 'b': 'A2', 'type': 'secondary', 'status': 'damaged'}],
        'vehicles': [{'center': 'H1', 'service': 'logistics', 'capacity': 100},
                     {'center': 'H1', 'service': 'logistics', 'capacity': 50},
                     {'center': 'H1', 'service': 'medical'}]}
    base.update(changes)
    return base


class BuildTests(unittest.TestCase):
    def test_conversion(self):
        scenario, fleet = build_custom(draft())
        roads = {r['id']: r for r in scenario['roads']}
        self.assertEqual(roads['R1']['distance_km'], 3.0)
        self.assertEqual(roads['R1']['travel_time_min'], 3.0)          # ana yol 60 km/sa
        self.assertEqual(roads['R2']['travel_time_min'], 9.6)          # 4 km sokak, 25 km/sa
        self.assertEqual(roads['R3']['status'], 'damaged')
        self.assertEqual([v['id'] for v in fleet['vehicles']], ['V1', 'V2', 'S1'])
        self.assertEqual({t['id']: (t['quantity'], t['urgency']) for t in fleet['tasks']},
                         {'A1-L': (120, 5), 'A1-S': (1, 5), 'A2-L': (40, 2)})

    def test_errors_are_clear(self):
        nodes = draft()['nodes']
        cases = [
            (draft(nodes=[n for n in nodes if n['type'] != 'hub']), 'depo'),
            (draft(nodes=[n for n in nodes if n['type'] != 'area']), 'afet noktası'),
            (draft(vehicles=[]), 'araç'),
            (draft(roads=[{'a': 'H1', 'b': 'H1'}]), 'kendisine'),
            (draft(roads=[{'a': 'H1', 'b': 'K1'}, {'a': 'K1', 'b': 'H1'}]), 'iki yol'),
            (draft(roads=[{'a': 'H1', 'b': 'X9'}]), 'olmayan'),
            (draft(vehicles=[{'center': 'A1', 'service': 'logistics', 'capacity': 10}]), 'depolara'),
            (draft(nodes=nodes + [dict(nodes[0])]), 'iki kez'),
            (draft(nodes=[*nodes[:2], {**nodes[2], 'urgency': 9}, nodes[3]]), 'aciliyet'),
            (draft(nodes=[*nodes[:2], {**nodes[2], 'injured': 500}, nodes[3]]), 'yaralı'),
            (draft(nodes=[*nodes[:2], {**nodes[2], 'koli': 0, 'medical': False}, {**nodes[3], 'koli': 0}]), 'ihtiyaç'),
            (draft(roads=[{'a': 'H1', 'b': 'K1', 'type': 'otoban'}]), 'tür'),
            (draft(nodes=[*nodes[:3], {**nodes[3], 'x': float('nan')}]), 'x'),
            ('metin', 'nesne'),
        ]
        for value, word in cases:
            with self.assertRaises(ValidationError, msg=word) as caught:
                build_custom(value)
            self.assertIn(word, str(caught.exception).lower() if word.islower() else str(caught.exception))

    def test_limits(self):
        many = [{'id': f'K{i}', 'type': 'junction', 'x': 0, 'y': 0} for i in range(201)]
        with self.assertRaises(ValidationError):
            build_custom(draft(nodes=many))


class SessionTests(unittest.TestCase):
    def test_custom_session_runs_and_compares(self):
        session = SimulationSession('ozel', custom=draft())
        self.assertEqual(session.state()['title'], 'Test')
        final = session.run_to_end()
        self.assertEqual(final['logistics']['requested'], 160)
        # 120 koli tek araca sığmaz (talep bölünmez): yalnız A2'nin 40 kolisi taşınır.
        self.assertEqual(final['logistics']['delivered'], 40)
        reasons = {t['id']: t['reason'] for t in final['tasks']}
        self.assertEqual(reasons['A1-L'], 'insufficient_capacity')
        rows = session.compare()
        self.assertEqual(len(rows), 4)
        self.assertEqual(next(r for r in rows if r['current'])['delivered'], 40)
        self.assertGreater(next(r for r in rows if r['key'] == 'kismi')['delivered'], 40)

    def test_hazards_work_on_custom_map(self):
        session = SimulationSession('ozel', custom=draft())
        session.apply_hazard('heyelan', {'x_km': 3, 'y_km': 2, 'radius_km': 0.5})
        self.assertEqual(session.hazards[-1]['closed'], 1)
        session.run_to_end()

    def test_custom_requires_draft(self):
        with self.assertRaises(ValidationError):
            SimulationSession('ozel')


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

    def call(self, path, body=None):
        request = Request(self.base + path, json.dumps(body).encode() if body is not None else None,
                          {'Content-Type': 'application/json'}, method='POST' if body is not None else 'GET')
        with urlopen(request) as response:
            return json.load(response)

    def test_custom_flow(self):
        state = self.call('/api/custom', {'draft': draft()})
        self.assertEqual(state['preset'], 'ozel')
        self.assertEqual(self.call('/api/map')['nodes'][0]['name'], 'Depo')
        again = self.call('/api/reset', {'preset': 'ozel', 'method': 'optimal'})
        self.assertEqual((again['preset'], again['method']), ('ozel', 'optimal'))
        self.assertEqual(self.call('/api/custom')['draft']['name'], 'Test')
        with self.assertRaises(HTTPError) as caught:
            self.call('/api/custom', {'draft': draft(vehicles=[])})
        self.assertEqual(caught.exception.code, 400)
        self.assertIn('araç', json.load(caught.exception)['error'])
        caught.exception.close()
        self.assertEqual(self.call('/api/state')['preset'], 'ozel')  # hatalı taslak oturumu bozmaz


if __name__ == '__main__':
    unittest.main()
