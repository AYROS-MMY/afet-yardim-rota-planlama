"""9. hafta: uçtan uca doğrulama komutu ve başlatma akışı."""

from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import socket
import tempfile
import unittest
from unittest import mock

from ayros import arayuz, dogrula

ROOT = Path(__file__).resolve().parents[1]


def busy_port():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(('127.0.0.1', 0))
    sock.listen(1)
    return sock, sock.getsockname()[1]


class ValidationCommandTests(unittest.TestCase):
    def test_all_checks_pass_and_json_is_written(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / 'dogrulama.json'
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                code = dogrula.main(['--json', str(out)])
            self.assertEqual(code, 0, buffer.getvalue())
            self.assertIn('Proje teslime hazır', buffer.getvalue())
            data = json.loads(out.read_text(encoding='utf-8'))
            self.assertEqual(data['passed'], data['total'])
            self.assertGreaterEqual(data['total'], 35)

    def test_every_expected_number_is_computed(self):
        expected = json.loads((ROOT / 'docs/rapor_sayilari.json').read_text(encoding='utf-8'))
        actual = dogrula.actual_values()
        for item in expected['kontroller']:
            self.assertIn(item['id'], actual)
            self.assertEqual(actual[item['id']], item['beklenen'], item['id'])

    def test_mismatch_is_reported_with_both_values(self):
        fake = {'kontroller': [{'id': 'h7_normal', 'kaynak': 'Test', 'aciklama': 'yanlış sayı',
                                'beklenen': {'ulasan_arac': 12, 'teslim_koli': 455}}]}
        report = dogrula.Report()
        with mock.patch.object(dogrula, 'EXPECTED') as path, redirect_stdout(io.StringIO()) as buffer:
            path.read_text.return_value = json.dumps(fake)
            dogrula.check_numbers(report)
        self.assertEqual(len(report.failed), 1)
        self.assertIn('beklenen', buffer.getvalue())
        self.assertIn('"ulasan_arac": 11', buffer.getvalue())

    def test_unknown_data_file_is_explained(self):
        with tempfile.TemporaryDirectory() as directory:
            data = Path(directory) / 'data'
            data.mkdir()
            (data / 'yeni_filo.json').write_text('{"vehicles": []}', encoding='utf-8')
            (data / 'bozuk.json').write_text('{bozuk', encoding='utf-8')
            report = dogrula.Report()
            with mock.patch.object(dogrula, 'ROOT', Path(directory)), redirect_stdout(io.StringIO()):
                dogrula.check_data(report)
        messages = [i['message'] for i in report.failed]
        self.assertEqual(len(messages), 2)
        self.assertTrue(any('hangi ağla' in m for m in messages))
        self.assertTrue(any(m.startswith('bozuk.json') for m in messages))

    def test_expected_file_sources_are_documented(self):
        expected = json.loads((ROOT / 'docs/rapor_sayilari.json').read_text(encoding='utf-8'))
        ids = [i['id'] for i in expected['kontroller']]
        self.assertEqual(len(ids), len(set(ids)))
        for item in expected['kontroller']:
            self.assertTrue(item['kaynak'] and item['aciklama'])


class StartupTests(unittest.TestCase):
    def test_busy_explicit_port_gives_clear_message(self):
        sock, port = busy_port()
        try:
            err = io.StringIO()
            with redirect_stderr(err), redirect_stdout(io.StringIO()):
                code = arayuz.main(['--port', str(port), '--no-browser'])
            self.assertEqual(code, 1)
            self.assertIn(f'{port} portu kullanımda', err.getvalue())
        finally:
            sock.close()

    def test_default_port_falls_back_to_next_free_port(self):
        sock, port = busy_port()
        try:
            with mock.patch.object(arayuz, 'DEFAULT_PORT', port):
                server, note = arayuz.bind_server(None)
            try:
                self.assertNotEqual(server.server_address[1], port)
                self.assertIn(f'{port} portu kullanımda', note)
            finally:
                server.server_close()
        finally:
            sock.close()

    def test_unknown_preset_is_rejected_before_serving(self):
        err = io.StringIO()
        with redirect_stderr(err), redirect_stdout(io.StringIO()):
            self.assertEqual(arayuz.main(['--preset', 'yok', '--port', '0', '--no-browser']), 1)
        self.assertIn('Bilinmeyen senaryo', err.getvalue())

    def test_windows_launchers_exist_with_crlf(self):
        for name in ('baslat.bat', 'dogrula.bat'):
            data = (ROOT / name).read_bytes()
            self.assertIn(b'\r\n', data)
            self.assertNotIn(b'\n', data.replace(b'\r\n', b''))
            self.assertIn(b'sys.version_info >= (3, 11)', data)
        self.assertIn(b'-m ayros.arayuz', (ROOT / 'baslat.bat').read_bytes())
        self.assertIn(b'-m ayros.dogrula', (ROOT / 'dogrula.bat').read_bytes())


if __name__ == '__main__':
    unittest.main()
