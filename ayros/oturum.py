"""Arayüz oturumu: hazır senaryo + Simulation + zamanlanmış yol olayları.

Bu katman hesap yapmaz; yalnız 7. haftanın Simulation motorunu çağırır ve
olay dosyalarını `python -m ayros.simulate` ile aynı kuralla uygular:
`after_step` adımına ulaşıldığında, bir sonraki ilerlemeden önce.
"""

from dataclasses import dataclass
from pathlib import Path

from .assignment import PartialPolicy, dispatch_from_dict, load_dispatch
from . import afet
from .deprem import Earthquake, earthquake_changes
from .model import NodeType, ValidationError
from .routing import CostModel
from .scenario import load_scenario, scenario_from_dict
from .ozel import build_custom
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
    hazards: tuple = ()          # ((adım, tür, parametreler), ...): adımdan sonra uygulanacak afetler
    group: str = 'Bölgesel ağ (rapor senaryoları)'


EGITIM, EGITIM_FILO = 'data/egitim_kasaba.json', 'data/egitim_kasaba_filo.json'
SEHIR, SEHIR_FILO = 'data/sehir_izgara.json', 'data/sehir_izgara_filo.json'
DAG, DAG_FILO = 'data/dag_koyleri.json', 'data/dag_koyleri_filo.json'
DELTA, DELTA_FILO = 'data/nehir_deltasi.json', 'data/nehir_deltasi_filo.json'
CUSTOM = 'ozel'
START, NEW, REPORT, LAB = 'Başlangıç', 'Farklı haritalar ve afetler', 'Bölgesel ağ (rapor senaryoları)', 'Deney ağları (küçük)'

PRESETS = {
    'egitim': Preset(
        'Yeşilköy: ilk adım (önerilen)',
        'Küçük, adlandırılmış bir kasaba. Depodan çıkan araçlar okul, pazar yeri, sanayi ve yamaç mahallesine '
        'yardım götürür. Sistemi tanımak için buradan başlayın.',
        EGITIM, EGITIM_FILO, group=START),
    'egitim_kopru': Preset(
        'Yeşilköy: eski köprü yıkılıyor',
        'İlk varıştan sonra derenin üzerindeki eski köprü kapanır. Pazar yerine giden araç yeni köprüden dolaşır.',
        EGITIM, EGITIM_FILO, 'data/egitim_kopru_yikiliyor.json', group=START),
    'egitim_yangin': Preset(
        'Yeşilköy: çarşıda yangın',
        'İkinci varıştan sonra çarşı kavşağında yangın çıkar ve dakikalar içinde büyür; yanan yollar kapanır, '
        'çevresi hasar görür. Araçlar yangının etrafından dolaşır; tam ortada kalan sağlık aracı mahsur kalır.',
        EGITIM, EGITIM_FILO, hazards=((2, 'yangin', {'x_km': 7.0, 'y_km': 3.4, 'growth_km_per_min': 0.08,
                                                      'max_radius_km': 1.6}),), group=START),
    'sehir': Preset(
        'Izgara şehir merkezi',
        'Düzenli sokaklar, iki bulvar. Bazı sokaklar baştan hasarlı (süre ×2). Bir araç müsait değil.',
        SEHIR, SEHIR_FILO, group=NEW),
    'sehir_yangin': Preset(
        'Şehirde yayılan yangın',
        'İlk varıştan sonra şehir merkezinde yangın başlar ve büyür. Izgarada çok alternatif yol olduğu için '
        'araçlar çoğunlukla küçük gecikmelerle hedefe ulaşır.',
        SEHIR, SEHIR_FILO, hazards=((1, 'yangin', {'x_km': 4.2, 'y_km': 4.2, 'growth_km_per_min': 0.1,
                                                    'max_radius_km': 2.6}),), group=NEW),
    'dag': Preset(
        'Dağ köyleri',
        'Kıvrımlı, dar dağ yolları ve az alternatif. Araç sayısı ve kapasitesi kısıtlı: bazı köylere ilk turda '
        'araç verilemez.',
        DAG, DAG_FILO, group=NEW),
    'dag_heyelan': Preset(
        'Dağ köyleri: heyelan',
        'İlk varıştan sonra Geçit ile Çamlıca köyü arasındaki yolda heyelan olur. Köye giden araç ormandan '
        'dolaşan uzun yola sapar.',
        DAG, DAG_FILO, hazards=((1, 'heyelan', {'x_km': 3.5, 'y_km': 4.9, 'radius_km': 0.4}),), group=NEW),
    'delta': Preset(
        'Nehir deltası',
        'Geniş bir nehrin iki yakası; iki köprü ve bir feribot iskelesi. İki depo, iki yakada.',
        DELTA, DELTA_FILO, group=NEW),
    'delta_sel': Preset(
        'Nehir deltası: taşkın',
        'İlk varıştan sonra nehir taşar (su seviyesi %80): bütün köprüler ve kıyıya yakın yollar kapanır, '
        'biraz daha uzaktakiler hasar görür. Araçlar sudan uzak yollardan dolaşır; teslimat gecikir.',
        DELTA, DELTA_FILO, hazards=((1, 'sel', {'level': 0.8}),), group=NEW),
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
        MICRO, 'data/hafta8_tek_bolge.json', partial=True, group=LAB),
    'mikro_iki_bolge': Preset(
        'Mikro: iki bölge aynı büyük aracı ister',
        'A (100 koli) ve B (110 koli). Koruma açıkken büyük araç B için saklanır.',
        MICRO, 'data/hafta8_iki_bolge.json', partial=True, protect_ratio=0.5, group=LAB),
    'mikro_kismi_izolasyon': Preset(
        'Mikro: kısmi teslimattan sonra uzak aracın yolu kesilir',
        'İlk varış adımından sonra R3 ve R5 kapanır. Kısmi teslimat açıkken 80 koli teslim edilir, uzak araç 20 koliyle K’de bekler.',
        MICRO, 'data/hafta8_tek_bolge.json', 'data/hafta8_kismi_sonra_izolasyon.json', partial=True, group=LAB),
}

STATUS_LABELS = {
    'idle': 'Görevsiz', 'unavailable': 'Müsait değil', 'ready': 'Düğümde, hazır',
    'en_route': 'Yolda', 'arrived': 'Hedefe ulaştı', 'blocked': 'Rota yok, bekliyor',
}


class SimulationSession:
    """Arayüzün tek durum kaynağı. Her yanıt motorun snapshot() çıktısıdır."""

    def __init__(self, preset: str = 'egitim', *, partial: bool | None = None,
                 protect_ratio: float | None = None, method: str | None = None, algorithm: str = 'astar',
                 root: Path = ROOT, custom: dict | None = None):
        self.root = Path(root)
        self.preset_key = preset
        self.custom = custom
        if preset == CUSTOM:
            if custom is None:
                raise ValidationError('Önce “Kendi senaryonu kur” ekranında bir senaryo oluşturun.')
            scenario_data, fleet_data = build_custom(custom)
            self.preset = Preset(scenario_data['name'], 'Kendi kurduğunuz senaryo. Düzenlemek için “Düzenle”ye basın.',
                                 '', '', group='Kendi senaryon')
        elif preset not in PRESETS:
            raise ValidationError(f'Bilinmeyen senaryo: {preset}')
        else:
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
        if preset == CUSTOM:
            self.scenario = scenario_from_dict(scenario_data)
            fleet = dispatch_from_dict(fleet_data, self.scenario.graph)
        else:
            self.scenario = load_scenario(self.root / self.preset.scenario)
            fleet = load_dispatch(self.root / self.preset.fleet, self.scenario.graph)
        self.fleet = fleet
        self.simulation = Simulation(self.scenario.graph, fleet, algorithm=algorithm,
                                     cost_model=CostModel(), partial=self.partial, method=self.method)
        self.history = []      # (dakika, değişiklikler, kaynak): karşılaştırmada aynen tekrarlanır
        self.earthquakes = []
        self.hazards = []      # arayüzde çizilecek bütün afetler (deprem dahil)
        self._fires = []       # (Fire, başlangıç dakikası, kayıt): her adımda büyür
        self.pending_hazards = {}
        for step, kind, params in self.preset.hazards:
            self.pending_hazards.setdefault(step, []).append((kind, dict(params)))
        self.pending = load_events(self.root / self.preset.events, self.scenario.graph) if self.preset.events else {}
        self.scheduled = {step: dict(changes) for step, changes in self.pending.items()}
        self._apply_due_events()

    def _change(self, changes: dict, source: str) -> dict:
        before = self.simulation.snapshot()
        state = self.simulation.change_roads(changes)
        applied = {k: v for k, v in changes.items() if before['roads'][k] != v}
        if applied:
            self.history.append((before['time_min'], applied, source))
        return state

    def _apply_due_events(self) -> dict:
        state = self.simulation.snapshot()
        if state['step'] in self.pending:
            state = self._change(self.pending.pop(state['step']), 'zamanlanmış olay')
        for kind, params in self.pending_hazards.pop(state['step'], []):
            state = self.apply_hazard(kind, params)
        return self._grow_fires()

    def _grow_fires(self) -> dict:
        state = self.simulation.snapshot()
        for fire, started, record in self._fires:
            elapsed = state['time_min'] - started
            occupied = {v['edge_id'] for v in state['vehicles'] if v['edge_id']}
            changes = afet.fire_changes(self.simulation.graph, fire, elapsed, skip=occupied)
            record['radius_km'] = round(fire.radius(elapsed), 3)
            record['active'] = record['radius_km'] < fire.max_radius_km
            if changes:
                state = self._change(changes, 'yangın')
                record['closed'] += sum(v == 'closed' for v in changes.values())
                record['damaged'] += sum(v == 'damaged' for v in changes.values())
        return state

    def apply_hazard(self, kind: str, params: dict) -> dict:
        """Afeti şimdiki ana uygula (deprem, yangın, sel, heyelan). Üzerinde araç olan yollar korunur."""
        if kind == 'deprem':
            quake = afet.build('deprem', params)
            return self.apply_earthquake(quake.x_km, quake.y_km, quake.radius_km, quake.severity, params.get('seed'))
        hazard = afet.build(kind, params)
        state = self.simulation.snapshot()
        occupied = {v['edge_id'] for v in state['vehicles'] if v['edge_id']}
        changes = afet.changes_for(kind, hazard, self.simulation.graph, self.scenario.river, 0.0, occupied)
        record = {'kind': kind, 'label': afet.LABELS[kind], 'time_min': state['time_min'],
                  'closed': sum(v == 'closed' for v in changes.values()),
                  'damaged': sum(v == 'damaged' for v in changes.values()), 'protected_roads': len(occupied)}
        if kind == 'yangin':
            record.update(x_km=hazard.x_km, y_km=hazard.y_km, radius_km=hazard.start_radius_km,
                          max_radius_km=hazard.max_radius_km, active=True)
            self._fires.append((hazard, state['time_min'], record))
        elif kind == 'heyelan':
            record.update(x_km=hazard.x_km, y_km=hazard.y_km, radius_km=hazard.radius_km)
        else:
            record.update(level=hazard.level)
        if changes:
            state = self._change(changes, afet.LABELS[kind].lower())
        self.hazards.append(record)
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
        return self._change(changes, 'elle')

    def apply_earthquake(self, x_km, y_km, radius_km=4.0, severity=0.7, seed=None) -> dict:
        """Deprem merkezli hasarı şimdiki ana uygula; üzerinde araç olan yollar korunur."""
        quake = Earthquake(x_km, y_km, radius_km, severity, len(self.earthquakes) if seed is None else seed)
        state = self.simulation.snapshot()
        occupied = {v['edge_id'] for v in state['vehicles'] if v['edge_id']}
        changes = earthquake_changes(self.simulation.graph, quake, skip=occupied)
        if changes:
            state = self._change(changes, 'deprem')
        record = {'x_km': x_km, 'y_km': y_km, 'radius_km': radius_km, 'severity': severity,
                  'seed': quake.seed, 'time_min': state['time_min'],
                  'closed': sum(v == 'closed' for v in changes.values()),
                  'damaged': sum(v == 'damaged' for v in changes.values()),
                  'protected_roads': len(occupied)}
        self.earthquakes.append(record)
        self.hazards.append({'kind': 'deprem', 'label': 'Deprem', **record})
        return state

    def compare(self) -> list[dict]:
        """Aynı yol olayları (aynı dakikalarda) ile dört atama politikasını sonuna kadar çalıştır."""
        policies = [('acgozlu', 'Önce en acil (açgözlü)', 'greedy', PartialPolicy()),
                    ('optimal', 'En çok yardım (optimal)', 'optimal', PartialPolicy()),
                    ('kismi', 'Yükü böl (kısmi teslimat)', 'greedy', PartialPolicy(True)),
                    ('kismi_koruma', 'Yükü böl + büyük aracı sakla (%50)', 'greedy', PartialPolicy(True, 0.5))]
        # Yangınlar kayıttan değil doğrudan modellenir (her adımda aynı kurala göre büyür); henüz
        # gerçekleşmemiş zamanlanmış olaylar ve afetler de her yöntemde aynı adımdan sonra uygulanır.
        fires = [(fire, started) for fire, started, _ in self._fires]
        replay = [h for h in self.history if h[2] != 'yangın']
        rows = []
        for key, label, method, partial in policies:
            sim = Simulation(self.scenario.graph, self.fleet, algorithm=self.algorithm, cost_model=CostModel(),
                             partial=partial, method=method)
            queue, run_fires = list(replay), list(fires)
            pending = dict(self.pending)
            pending_hz = {step: list(items) for step, items in self.pending_hazards.items()}
            skipped = 0

            def apply(changes, state):
                nonlocal skipped
                occupied = {v['edge_id'] for v in state['vehicles'] if v['edge_id']}
                usable = {k: v for k, v in changes.items() if k not in occupied}
                skipped += len(changes) - len(usable)
                return sim.change_roads(usable) if usable else state

            state = sim.snapshot()
            for _ in range(100000):
                if state['step'] in pending:
                    state = apply(pending.pop(state['step']), state)
                for kind, params in pending_hz.pop(state['step'], []):
                    hazard = afet.build(kind, params)
                    if kind == 'yangin':
                        run_fires.append((hazard, state['time_min']))
                    else:
                        state = apply(afet.changes_for(kind, hazard, sim.graph, self.scenario.river), state)
                while queue and queue[0][0] <= state['time_min'] + 1e-9:
                    state = apply(queue.pop(0)[1], state)
                for fire, started in run_fires:
                    if state['time_min'] >= started - 1e-9:
                        state = apply(afet.fire_changes(sim.graph, fire, state['time_min'] - started), state)
                if not state['can_advance']:
                    if not queue:
                        break
                    queue.pop(0)  # Simülasyon bitti; kalan olaylar sonucu değiştirmez.
                    continue
                state = sim.step()
            drops = [(e['time_min'], e['quantity']) for e in state['events'] if e['kind'] in ('delivered', 'partially_delivered')]
            koli = sum(q for _, q in drops)
            teams = [t for t in state['tasks'] if t['service'] != 'logistics']
            used = [v for v in state['vehicles'] if v['task_id']]
            rows.append({'key': key, 'label': label, 'current': (method, partial) == (self.method, self.partial),
                         'delivered': state['logistics']['delivered'], 'requested': state['logistics']['requested'],
                         'on_vehicle': state['logistics']['reserved'], 'unassigned': state['logistics']['unassigned'],
                         'teams': sum(t['team_arrived'] for t in teams), 'teams_total': len(teams),
                         'blocked': sum(v['status'] == 'blocked' for v in state['vehicles']),
                         'mean_delivery_min': round(sum(t * q for t, q in drops) / koli, 2) if koli else None,
                         'last_delivery_min': round(max((t for t, _ in drops), default=0), 2) if drops else None,
                         'distance_km': round(sum(v['completed_distance_km'] for v in used), 2),
                         'skipped_changes': skipped})
        return rows

    def state(self) -> dict:
        return {'preset': self.preset_key, 'title': self.preset.title,
                'description': self.preset.description,
                'partial': {'enabled': self.partial.enabled, 'protect_ratio': self.partial.protect_ratio},
                'method': self.method,
                'scheduled_events': [{'after_step': s, 'changes': c, 'applied': s not in self.pending}
                                     for s, c in sorted(self.scheduled.items())],
                'earthquakes': self.earthquakes,
                'hazards': self.hazards,
                'change_log': [{'time_min': t, 'source': src, 'count': len(c)} for t, c, src in self.history],
                'river': bool(self.scenario.river),
                'snapshot': self.simulation.snapshot()}

    def map_data(self) -> dict:
        graph = self.scenario.graph
        fleet = {v.id: {'capacity': v.capacity, 'service': v.service, 'available': v.available}
                 for v in self.fleet.vehicles}
        return {
            'name': self.scenario.name,
            'nodes': [{'id': n.id, 'name': n.name, 'type': n.node_type.value, 'x': n.x_km, 'y': n.y_km,
                       'urgency': n.urgency_level if n.node_type == NodeType.DISASTER_AREA else None,
                       'affected': n.affected_count if n.node_type == NodeType.DISASTER_AREA else None,
                       'injured': n.injured_count if n.node_type == NodeType.DISASTER_AREA else None}
                      for n in graph.nodes.values()],
            'roads': [{'id': r.id, 'source': r.source, 'target': r.target, 'via': [list(p) for p in r.via],
                       'type': r.road_type, 'distance_km': r.distance_km, 'travel_time_min': r.travel_time_min}
                      for r in graph.roads.values()],
            'river': [list(p) for p in self.scenario.river],
            'fleet': fleet,
            'centers': {v.id: v.center for v in self.fleet.vehicles},
        }


def _tags(preset: Preset) -> list[str]:
    names = {MICRO: 'Küçük ağ', REGIONAL: 'Bölgesel ağ', EGITIM: 'Kasaba', SEHIR: 'Şehir', DAG: 'Dağ', DELTA: 'Nehir'}
    tags = [names.get(preset.scenario, 'Harita')]
    if preset.events:
        tags.append('Yol olayı')
    for _, kind, _ in preset.hazards:
        tags.append(afet.LABELS[kind])
    if preset.method == 'optimal':
        tags.append('Optimal')
    if preset.partial:
        tags.append('Kısmi teslimat')
    if preset.protect_ratio:
        tags.append('Koruma')
    return tags


def presets_payload() -> list[dict]:
    return [{'key': key, 'title': p.title, 'description': p.description, 'partial': p.partial,
             'protect_ratio': p.protect_ratio, 'method': p.method, 'tags': _tags(p), 'group': p.group}
            for key, p in PRESETS.items()]
