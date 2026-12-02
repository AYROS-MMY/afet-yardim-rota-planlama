"""8. hafta yerel arayüzü: python -m ayros.arayuz

Yalnız standart kütüphane kullanır. Sunucu 127.0.0.1 üzerinde çalışır; tarayıcı
sayfası hiçbir rota veya teslimat hesabı yapmaz, her düğmede motorun döndürdüğü
durumu çizer. Uç noktalar:

  GET  /                 arayüz sayfası
  GET  /api/presets      hazır senaryolar
  GET  /api/map          düğüm/yol geometrisi
  GET  /api/state        güncel durum (motor snapshot'ı)
  POST /api/reset        {"preset": "...", "method": "greedy|optimal", "partial": bool, "protect_ratio": 0.5}
  POST /api/step         bir varış adımı
  POST /api/run          sona kadar ilerlet
  POST /api/roads        {"changes": {"R178": "closed"}}
  POST /api/earthquake   {"x_km": 18, "y_km": 8, "radius_km": 5, "severity": 0.8}
  GET  /api/custom       son kurulan senaryo taslağı
  POST /api/custom       {"draft": {...}}  kullanıcının kurduğu senaryoyla başlat (ayros/ozel.py)
  POST /api/hazard       {"kind": "yangin", "params": {"x_km": 7, "y_km": 3.4}}  (deprem|yangin|sel|heyelan)
  POST /api/compare      aynı yol olaylarıyla dört atama politikasının sonuçları
"""

import argparse
import errno
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
import threading
import webbrowser

from .console import safe_console
from .model import ValidationError
from .oturum import SimulationSession, presets_payload

PAGE = Path(__file__).with_name('arayuz.html')
DEFAULT_PORT = 8765
MAX_BODY = 64 * 1024


class App:
    """Tek kullanıcılı oturum; istekler bir kilitle sırayla işlenir."""

    def __init__(self, preset: str = 'egitim'):
        self.lock = threading.Lock()
        self.custom = None     # kullanıcının son kurduğu senaryo taslağı
        self.session = SimulationSession(preset)

    def handle(self, method: str, path: str, body: dict) -> tuple[int, dict]:
        with self.lock:
            try:
                if method == 'GET' and path == '/api/presets':
                    return 200, {'presets': presets_payload(), 'current': self.session.preset_key}
                if method == 'GET' and path == '/api/map':
                    return 200, self.session.map_data()
                if method == 'GET' and path == '/api/state':
                    return 200, self.session.state()
                if method == 'POST' and path == '/api/reset':
                    preset = body.get('preset', self.session.preset_key)
                    partial = body.get('partial')
                    ratio = body.get('protect_ratio')
                    method = body.get('method')
                    if partial is not None and type(partial) is not bool:
                        raise ValidationError('partial true/false olmalıdır.')
                    if method is not None and method not in ('greedy', 'optimal'):
                        raise ValidationError('method greedy veya optimal olmalıdır.')
                    self.session = SimulationSession(preset, partial=partial, protect_ratio=ratio, method=method,
                                                     custom=self.custom)
                    return 200, self.session.state()
                if method == 'GET' and path == '/api/custom':
                    return 200, {'draft': self.custom}
                if method == 'POST' and path == '/api/custom':
                    draft = body.get('draft')
                    session = SimulationSession('ozel', custom=draft)  # önce doğrula, sonra değiştir
                    self.custom, self.session = draft, session
                    return 200, self.session.state()
                if method == 'POST' and path == '/api/step':
                    self.session.step()
                    return 200, self.session.state()
                if method == 'POST' and path == '/api/run':
                    self.session.run_to_end()
                    return 200, self.session.state()
                if method == 'POST' and path == '/api/roads':
                    changes = body.get('changes')
                    if not isinstance(changes, dict) or not changes:
                        raise ValidationError('changes boş olmayan bir nesne olmalıdır.')
                    self.session.change_roads(changes)
                    return 200, self.session.state()
                if method == 'POST' and path == '/api/earthquake':
                    try:
                        args = {k: body[k] for k in ('x_km', 'y_km')}
                    except KeyError:
                        raise ValidationError('Deprem için x_km ve y_km gerekir.') from None
                    for key in ('radius_km', 'severity'):
                        if key in body:
                            args[key] = body[key]
                    self.session.apply_earthquake(**args)
                    return 200, self.session.state()
                if method == 'POST' and path == '/api/hazard':
                    kind, params = body.get('kind'), body.get('params', {})
                    if not isinstance(kind, str):
                        raise ValidationError('kind (deprem, yangin, sel, heyelan) gerekir.')
                    self.session.apply_hazard(kind, params)
                    return 200, self.session.state()
                if method == 'POST' and path == '/api/compare':
                    return 200, {'rows': self.session.compare(), 'events': len(self.session.history)}
                return 404, {'error': 'Bulunamadı'}
            except ValidationError as error:
                return 400, {'error': str(error)}


def make_handler(app: App):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):  # Konsolu sessiz tut.
            pass

        def _send(self, status, payload, content_type='application/json; charset=utf-8'):
            data = payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            path = self.path.split('?', 1)[0]
            if path in ('/', '/index.html'):
                return self._send(200, PAGE.read_bytes(), 'text/html; charset=utf-8')
            status, payload = app.handle('GET', path, {})
            self._send(status, payload)

        def do_POST(self):
            length = int(self.headers.get('Content-Length') or 0)
            if length > MAX_BODY:
                return self._send(413, {'error': 'İstek çok büyük.'})
            try:
                body = json.loads(self.rfile.read(length) or b'{}')
                if not isinstance(body, dict):
                    raise ValueError
            except ValueError:
                return self._send(400, {'error': 'Geçersiz JSON.'})
            status, payload = app.handle('POST', self.path.split('?', 1)[0], body)
            self._send(status, payload)

    return Handler


class LocalServer(ThreadingHTTPServer):
    # Windows'ta SO_REUSEADDR dolu bir portu sessizce paylaştırır; orada kapalı tutulur.
    allow_reuse_address = sys.platform != 'win32'
    daemon_threads = True


def create_server(port: int = DEFAULT_PORT, preset: str = 'egitim') -> ThreadingHTTPServer:
    return LocalServer(('127.0.0.1', port), make_handler(App(preset)))


def bind_server(port: int | None = None, preset: str = 'egitim'):
    """Sunucuyu aç. Port verilmezse 8765'ten başlayıp ilk boş portu kullan.

    Döner: (sunucu, kullanıcıya gösterilecek not veya None). Açılamazsa OSError
    yerine anlaşılır Türkçe mesajlı OSError fırlatır.
    """
    ports = [port] if port is not None else list(range(DEFAULT_PORT, DEFAULT_PORT + 10))
    for candidate in ports:
        try:
            server = create_server(candidate, preset)
        except OSError as error:
            if error.errno in (errno.EADDRINUSE, errno.EACCES, 10048, 10013):
                continue
            raise OSError(f'sunucu başlatılamadı: {error}') from error
        note = None
        if port is None and candidate != DEFAULT_PORT:
            note = f'{DEFAULT_PORT} portu kullanımda olduğu için {candidate} kullanıldı.'
        return server, note
    if port is not None:
        raise OSError(f'{port} portu kullanımda. Arayüz zaten açık olabilir: http://127.0.0.1:{port}/ '
                      'adresini deneyin ya da --port ile başka bir port seçin.')
    raise OSError(f'{ports[0]}-{ports[-1]} portlarının hepsi kullanımda. --port ile başka bir port seçin.')


def main(argv=None):
    safe_console()
    parser = argparse.ArgumentParser(description='AYROS | Yerel simülasyon arayüzü')
    parser.add_argument('--port', type=int, help='Varsayılan 8765; doluysa sıradaki boş port denenir')
    parser.add_argument('--preset', default='egitim')
    parser.add_argument('--no-browser', action='store_true', help='Tarayıcıyı otomatik açma')
    args = parser.parse_args(argv)
    try:
        server, note = bind_server(args.port, args.preset)
    except (ValidationError, OSError) as error:
        print(f'Hata: {error}', file=sys.stderr)
        return 1
    if note:
        print(note)
    url = f'http://127.0.0.1:{server.server_address[1]}/'
    print(f'AYROS arayüzü: {url}  (durdurmak için Ctrl+C)')
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
