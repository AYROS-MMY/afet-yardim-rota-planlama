"""Arayüz oturumu: hazır senaryo + Simulation + zamanlanmış yol olayları.

Bu katman hesap yapmaz; yalnız 7. haftanın Simulation motorunu çağırır ve
olay dosyalarını `python -m ayros.simulate` ile aynı kuralla uygular:
`after_step` adımına ulaşıldığında, bir sonraki ilerlemeden önce.
"""

from dataclasses import dataclass
from pathlib import Path

from .assignment import PartialPolicy, load_dispatch
from .model import NodeType, ValidationError
from .routing import CostModel
from .scenario import load_scenario
from .simulate import load_events
from .simulation import Simulation

ROOT = Path(__file__).resolve().parents[1]
REGIONAL = 'data/bolgesel_ag.json'
FLEET_12 = 'data/gorev_senaryosu_12_arac.json'
MICRO = 'data/hafta8_kismi_ag.json'


@dataclass(frozen=True)
class Preset:
    title: str
    description: str
    scenario: str
    fleet: str
    events: str | None = None
    partial: bool = False
    protect_ratio: float = 0.0
    method: str = 'greedy'


PRESETS = {
    'normal': Preset(
        'Normal teslimat (12 araç)',
        'Yol olayı yok. 11 görev atanır; V05 müsait değildir, A12 hiçbir merkezden erişilemez.',
        REGIONAL, FLEET_12),
    'kopru_kapanmasi': Preset(
        'Köprü kapanması → alternatif rota',
        'İlk varış adımından sonra R178 köprüsü kapanır. S02 bulunduğu düğümden R179 üzerinden yeni rota hesaplar.',
        REGIONAL, FLEET_12, 'data/hafta7_bolgesel_kopru_kapanmasi.json'),
    'tum_kopruler_kapali': Preset(
        'Tüm köprüler kapalı → hedefe giriş yok',
        'İlk adımdan sonra üç köprü de kapanır. S02 ve V04 hedefe yol bulamaz ve bekler; yükleri araçta kalır.',
        REGIONAL, FLEET_12, 'data/hafta7_bolgesel_tum_kopruler_kapali.json'),
    'optimal': Preset(
        'Optimal eşleştirme (12 araç)',
        'Aynı kurallar, araçlar Macar yöntemiyle eşleştirilir: 7 lojistik araçla 455 yerine 565 koli taşınır.',
        REGIONAL, FLEET_12, method='optimal'),
    'kismi_teslimat': Preset(
        'Kısmi teslimat açık (12 araç)',
        'Lojistik talepler en yakın araçtan başlayarak birden fazla araca bölünebilir.',
        REGIONAL, FLEET_12, partial=True),
    'kismi_koruma': Preset(
        'Kısmi teslimat + büyük araç koruması',
        'Bölünmeden kalan yük, aracın kapasitesinin %50’sinden azsa o araç kullanılmaz.',
        REGIONAL, FLEET_12, partial=True, protect_ratio=0.5),
    'mikro_yakin_uzak': Preset(
        'Mikro: yakın 80 / uzak 120 kapasite',
        'A noktasına 100 koli. Kısmi teslimat açıkken yakın araç 80 koliyi 2. dakikada, uzak araç kalan 20 koliyi 10. dakikada getirir.',
        MICRO, 'data/hafta8_tek_bolge.json', partial=True),
    'mikro_iki_bolge': Preset(
        'Mikro: iki bölge aynı büyük aracı ister',
        'A (100 koli) ve B (110 koli). Koruma açıkken büyük araç B için saklanır.',
        MICRO, 'data/hafta8_iki_bolge.json', partial=True, protect_ratio=0.5),
    'mikro_kismi_izolasyon': Preset(
        'Mikro: kısmi teslimattan sonra uzak aracın yolu kesilir',
        'İlk varış adımından sonra R3 ve R5 kapanır. Kısmi teslimat açıkken 80 koli teslim edilir, uzak araç 20 koliyle K’de bekler.',
        MICRO, 'data/hafta8_tek_bolge.json', 'data/hafta8_kismi_sonra_izolasyon.json', partial=True),
}

STATUS_LABELS = {
    'idle': 'Görevsiz', 'unavailable': 'Müsait değil', 'ready': 'Düğümde, hazır',
    'en_route': 'Yolda', 'arrived': 'Hedefe ulaştı', 'blocked': 'Rota yok, bekliyor',
}


class SimulationSession:
    """Arayüzün tek durum kaynağı. Her yanıt motorun snapshot() çıktısıdır."""

    def __init__(self, preset: str = 'normal', *, partial: bool | None = None,
                 protect_ratio: float | None = None, method: str | None = None, algorithm: str = 'astar',
                 root: Path = ROOT):
        if preset not in PRESETS:
            raise ValidationError(f'Bilinmeyen senaryo: {preset}')
        self.root = Path(root)
        self.preset_key = preset
        self.preset = PRESETS[preset]
        enabled = self.preset.partial if partial is None else partial
        ratio = (self.preset.protect_ratio if protect_ratio is None else protect_ratio) if enabled else 0.0
        self.partial = PartialPolicy(enabled, ratio)
        self.method = self.preset.method if method is None else method
        if self.method == 'optimal' and enabled:
            if partial:  # Kullanıcı ikisini birlikte istedi.
                raise ValidationError('Optimal eşleştirme kısmi teslimatla birlikte kullanılamaz.')
            self.partial = PartialPolicy()
        self.algorithm = algorithm
        self.scenario = load_scenario(self.root / self.preset.scenario)
        fleet = load_dispatch(self.root / self.preset.fleet, self.scenario.graph)
        self.fleet = fleet
        self.simulation = Simulation(self.scenario.graph, fleet, algorithm=algorithm,
                                     cost_model=CostModel(), partial=self.partial, method=self.method)
        self.pending = load_events(self.root / self.preset.events, self.scenario.graph) if self.preset.events else {}
        self.scheduled = {step: dict(changes) for step, changes in self.pending.items()}
        self._apply_due_events()

    def _apply_due_events(self) -> dict:
        state = self.simulation.snapshot()
        if state['step'] in self.pending:
            state = self.simulation.change_roads(self.pending.pop(state['step']))
        return state

    def step(self) -> dict:
        self.simulation.step()
        return self._apply_due_events()

    def run_to_end(self, limit: int = 10000) -> dict:
        state = self.simulation.snapshot()
        for _ in range(limit):
            if not state['can_advance']:
                return state
            state = self.step()
        raise ValidationError('Adım sınırı aşıldı.')

    def change_roads(self, changes: dict) -> dict:
        return self.simulation.change_roads(changes)

    def state(self) -> dict:
        return {'preset': self.preset_key, 'title': self.preset.title,
                'description': self.preset.description,
                'partial': {'enabled': self.partial.enabled, 'protect_ratio': self.partial.protect_ratio},
                'method': self.method,
                'scheduled_events': [{'after_step': s, 'changes': c, 'applied': s not in self.pending}
                                     for s, c in sorted(self.scheduled.items())],
                'snapshot': self.simulation.snapshot()}

    def map_data(self) -> dict:
        graph = self.scenario.graph
        fleet = {v.id: {'capacity': v.capacity, 'service': v.service, 'available': v.available}
                 for v in self.fleet.vehicles}
        return {
            'name': self.scenario.name,
            'nodes': [{'id': n.id, 'name': n.name, 'type': n.node_type.value, 'x': n.x_km, 'y': n.y_km,
                       'urgency': n.urgency_level if n.node_type == NodeType.DISASTER_AREA else None}
                      for n in graph.nodes.values()],
            'roads': [{'id': r.id, 'source': r.source, 'target': r.target, 'via': [list(p) for p in r.via],
                       'type': r.road_type, 'distance_km': r.distance_km, 'travel_time_min': r.travel_time_min}
                      for r in graph.roads.values()],
            'river': [list(p) for p in self.scenario.river],
            'fleet': fleet,
        }


def presets_payload() -> list[dict]:
    return [{'key': key, 'title': p.title, 'description': p.description, 'partial': p.partial,
             'protect_ratio': p.protect_ratio, 'method': p.method} for key, p in PRESETS.items()]
