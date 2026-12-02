"""8. hafta: yerel arayüz oturumu ve HTTP uç noktaları."""

from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from ayros.arayuz import create_server
from ayros.model import ValidationError
from ayros.oturum import PRESETS, SimulationSession
from ayros.simulate import main as simulate_main

ROOT = Path(__file__).resolve().parents[1]


class SessionTests(unittest.TestCase):
    def test_every_preset_runs_and_keeps_accounting(self):
        for key in PRESETS:
            session = SimulationSession(key)
            for _ in range(500):
                state = session.simulation.snapshot()
                for task in state['tasks']:
                    done = task['delivered'] if task['service'] == 'logistics' else int(task['team_arrived'])
                    self.assertEqual(done + task['reserved'] + task['unassigned'], task['requested'], key)
                if not state['can_advance']:
                    break
                session.step()
            self.assertFalse(session.state()['snapshot']['can_advance'], key)
            self.assertTrue(all(e['applied'] for e in session.state()['scheduled_events']), key)

    def test_session_matches_command_line_engine(self):
        """Ekran ile hesap motorunun araç ve görev durumları eşleşmeli."""
        cases = {'normal': [], 'kopru_kapanmasi': ['--events', 'data/hafta7_bolgesel_kopru_kapanmasi.json'],
                 'tum_kopruler_kapali': ['--events', 'data/hafta7_bolgesel_tum_kopruler_kapali.json'],
                 'kismi_koruma': ['--partial', '--protect-ratio', '0.5']}
        for key, extra in cases.items():
            with tempfile.TemporaryDirectory() as directory:
                out = Path(directory) / 'cli.json'
                args = ['--scenario', str(ROOT / 'data/bolgesel_ag.json'),
                        '--fleet', str(ROOT / 'data/gorev_senaryosu_12_arac.json'), '--json', str(out)]
                args += [str(ROOT / a) if a.startswith('data/') else a for a in extra]
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(simulate_main(args), 0)
                cli = json.loads(out.read_text(encoding='utf-8'))['final']
            ui = SimulationSession(key).run_to_end()
            self.assertEqual(json.loads(json.dumps(ui)), cli, key)

    def test_acceptance_scenarios_are_explainable(self):
        normal = SimulationSession('normal').run_to_end()
        self.assertEqual(sum(v['status'] == 'arrived' for v in normal['vehicles']), 11)
        self.assertEqual(normal['logistics']['delivered'], 455)
        self.assertEqual(next(v for v in normal['vehicles'] if v['id'] == 'V05')['status'], 'unavailable')
        self.assertEqual(next(t for t in normal['tasks'] if t['target'] == 'A12')['reason'], 'unreachable')
        bridge = SimulationSession('kopru_kapanmasi').run_to_end()
        s02 = next(v for v in bridge['vehicles'] if v['id'] == 'S02')
        self.assertEqual(s02['reroutes'], 1)
        self.assertAlmostEqual(s02['arrival_at'], 67.79)
        closed = SimulationSession('tum_kopruler_kapali').run_to_end()
        self.assertEqual({v['id'] for v in closed['vehicles'] if v['status'] == 'blocked'}, {'S02', 'V04'})
        self.assertEqual(closed['logistics']['delivered'], 405)

    def test_overrides_and_validation(self):
        off = SimulationSession('mikro_yakin_uzak', partial=False)
        self.assertFalse(off.partial.enabled)
        self.assertEqual(off.run_to_end()['logistics']['delivered'], 100)
        protect = SimulationSession('mikro_yakin_uzak', protect_ratio=0.5)
        self.assertEqual(protect.run_to_end()['logistics']['delivered'], 80)
        self.assertEqual(SimulationSession('kismi_koruma', partial=False).partial.protect_ratio, 0)
        with self.assertRaises(ValidationError):
            SimulationSession('yok')
        session = SimulationSession('mikro_yakin_uzak')
        session.step()
        with self.assertRaises(ValidationError):
            session.change_roads({'R2': 'closed'})  # V-UZAK bu yolun üzerinde.
        state = session.change_roads({'R3': 'closed'})
        self.assertTrue(next(v for v in state['vehicles'] if v['id'] == 'V-UZAK')['reroute_pending'])

    def test_map_data_contains_geometry_and_fleet(self):
        data = SimulationSession('normal').map_data()
        self.assertEqual((len(data['nodes']), len(data['roads'])), (180, 348))
        self.assertEqual(data['fleet']['V05'], {'capacity': 200, 'service': 'logistics', 'available': False})
        self.assertEqual(data['centers']['V03'], 'H1')
        a08 = next(n for n in data['nodes'] if n['id'] == 'A08')
        self.assertEqual((a08['urgency'], a08['affected'], a08['injured']), (5, 181, 20))
        self.assertTrue(data['river'])


class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = create_server(0)
        cls.base = f'http://127.0.0.1:{cls.server.server_address[1]}'
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def call(self, method, path, body=None, raw=None):
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else b'')
        request = Request(self.base + path, data=data if method == 'POST' else None, method=method,
                          headers={'Content-Type': 'application/json'})
        try:
            with urlopen(request, timeout=10) as response:
                return response.status, response.read()
        except HTTPError as error:
            return error.code, error.read()

    def json(self, method, path, body=None):
        status, data = self.call(method, path, body)
        return status, json.loads(data)

    def test_page_and_presets(self):
        status, page = self.call('GET', '/')
        self.assertEqual(status, 200)
        html = page.decode('utf-8')
        self.assertIn('AYROS MMY', html)
        # Tarayıcı testinin (scripts/arayuz_tarayici_testi.py) dayandığı denetimler sayfada olmalı.
        for element in ('id="scenarios"', 'id="map"', 'id="playBtn"', 'id="stepBtn"', 'id="runBtn"', 'id="resetBtn"',
                        'id="quakeBtn"', 'id="cmpBtn"', 'id="partial"', 'id="ratio"', 'id="mOptimal"', 'id="guide"'):
            self.assertIn(element, html)
        status, presets = self.json('GET', '/api/presets')
        self.assertEqual([p['key'] for p in presets['presets']], list(PRESETS))
        tags = {p['key']: p['tags'] for p in presets['presets']}
        self.assertEqual(tags['kopru_kapanmasi'], ['Bölgesel ağ', 'Yol olayı'])
        self.assertIn('Optimal', tags['optimal'])

    def test_controls_return_engine_state(self):
        status, state = self.json('POST', '/api/reset', {'preset': 'kopru_kapanmasi'})
        self.assertEqual((status, state['snapshot']['step']), (200, 0))
        for _ in range(3):
            status, state = self.json('POST', '/api/step')
        self.assertEqual(state['snapshot']['step'], 3)
        self.assertEqual(state['snapshot']['roads']['R178'], 'closed')
        _, again = self.json('GET', '/api/state')
        self.assertEqual(again, state)
        status, final = self.json('POST', '/api/run')
        self.assertFalse(final['snapshot']['can_advance'])
        _, reset = self.json('POST', '/api/reset', {})
        self.assertEqual(reset['snapshot']['step'], 0)

    def test_road_change_and_errors(self):
        self.json('POST', '/api/reset', {'preset': 'mikro_yakin_uzak'})
        status, state = self.json('POST', '/api/roads', {'changes': {'R3': 'damaged'}})
        self.assertEqual((status, state['snapshot']['roads']['R3']), (200, 'damaged'))
        for body, message in (({'changes': {'R99': 'closed'}}, 'Yol bulunamadı'),
                              ({'changes': {'R3': 'flooded'}}, 'geçersiz yol durumu'),
                              ({'changes': {}}, 'boş olmayan')):
            status, error = self.json('POST', '/api/roads', body)
            self.assertEqual(status, 400)
            self.assertIn(message, error['error'])
        self.assertEqual(self.json('POST', '/api/reset', {'preset': 'yok'})[0], 400)
        self.assertEqual(self.json('POST', '/api/reset', {'partial': 'evet'})[0], 400)
        self.assertEqual(self.json('POST', '/api/reset', {'partial': True, 'protect_ratio': 2})[0], 400)
        self.assertEqual(self.json('POST', '/api/reset', {'method': 'rastgele'})[0], 400)
        status, state = self.json('POST', '/api/reset', {'preset': 'normal', 'method': 'optimal'})
        self.assertEqual((status, state['method']), (200, 'optimal'))
        _, final = self.json('POST', '/api/run')
        self.assertEqual(final['snapshot']['logistics']['delivered'], 565)
        self.assertEqual(self.call('POST', '/api/step', raw=b'{bozuk')[0], 400)
        self.assertEqual(self.call('GET', '/api/yok')[0], 404)


if __name__ == '__main__':
    unittest.main()
