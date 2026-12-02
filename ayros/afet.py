"""Afet türleri: yol ağına etkileri (deprem ayros/deprem.py'dedir).

Her afet, o anki yol durumlarından yalnız *kötüleştiren* değişiklikleri döndürür
({yol: 'damaged' | 'closed'}). Üzerinde araç bulunan yollar (skip) değiştirilmez.
Katsayılar modelleme varsayımıdır; gerçek yangın/taşkın/heyelan modeli değildir.

  Yangın  : Bir noktadan başlar ve zamanla büyür (yarıçap = başlangıç + hız × geçen süre,
            en çok max_radius). Yangın alanının iç %70'indeki yollar kapanır, kenarındaki
            yollar hasarlanır (duman, enkaz). Simülasyon ilerledikçe yeniden uygulanır.
  Sel     : Haritadaki nehir çizgisine yakın yollar etkilenir. Su seviyesi (0–1) arttıkça
            etkilenen şerit genişler; nehre çok yakın yollar ve seviye ≥ 0,7 iken köprüler kapanır.
  Heyelan : Küçük bir alanda (yarıçap) bütün yolları anında kapatır.
"""

from dataclasses import dataclass
from math import isfinite

from .deprem import Earthquake, _segment_distance, earthquake_changes, road_distance
from .model import Graph, RoadStatus, ValidationError

KINDS = ('deprem', 'yangin', 'sel', 'heyelan')
LABELS = {'deprem': 'Deprem', 'yangin': 'Yangın', 'sel': 'Sel (taşkın)', 'heyelan': 'Heyelan'}


def _number(value, name, low, high, *, low_open=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
        raise ValidationError(f'{name} sonlu bir sayı olmalıdır.')
    if value < low or value > high or (low_open and value == low):
        raise ValidationError(f'{name} {low}–{high} aralığında olmalıdır.')
    return float(value)


@dataclass(frozen=True)
class Fire:
    x_km: float
    y_km: float
    start_radius_km: float = 0.6
    growth_km_per_min: float = 0.06
    max_radius_km: float = 3.0

    def __post_init__(self):
        _number(self.x_km, 'Yangın x', -1e6, 1e6)
        _number(self.y_km, 'Yangın y', -1e6, 1e6)
        _number(self.start_radius_km, 'Yangın başlangıç yarıçapı', 0, 20, low_open=True)
        _number(self.growth_km_per_min, 'Yangın yayılma hızı', 0, 2)
        _number(self.max_radius_km, 'Yangın en büyük yarıçapı', 0, 30, low_open=True)
        if self.max_radius_km < self.start_radius_km:
            raise ValidationError('Yangının en büyük yarıçapı başlangıç yarıçapından küçük olamaz.')

    def radius(self, elapsed_min: float) -> float:
        return min(self.max_radius_km, self.start_radius_km + self.growth_km_per_min * max(0.0, elapsed_min))


@dataclass(frozen=True)
class Flood:
    level: float = 0.6

    def __post_init__(self):
        _number(self.level, 'Su seviyesi', 0, 1, low_open=True)

    @property
    def close_km(self):
        return 0.15 + 0.45 * self.level

    @property
    def damage_km(self):
        return 0.35 + 1.1 * self.level


@dataclass(frozen=True)
class Landslide:
    x_km: float
    y_km: float
    radius_km: float = 0.7

    def __post_init__(self):
        _number(self.x_km, 'Heyelan x', -1e6, 1e6)
        _number(self.y_km, 'Heyelan y', -1e6, 1e6)
        _number(self.radius_km, 'Heyelan yarıçapı', 0, 5, low_open=True)


def _worsen(graph, road_id, target, skip, changes):
    status = graph.roads[road_id].status
    if road_id in skip or status == RoadStatus.CLOSED:
        return
    if target == RoadStatus.DAMAGED and status != RoadStatus.OPEN:
        return
    changes[road_id] = target.value


def fire_changes(graph: Graph, fire: Fire, elapsed_min: float, *, skip=frozenset()) -> dict[str, str]:
    radius = fire.radius(elapsed_min)
    changes = {}
    for road_id in sorted(graph.roads):
        d = road_distance(graph, road_id, fire.x_km, fire.y_km)
        if d < 0.7 * radius:
            _worsen(graph, road_id, RoadStatus.CLOSED, skip, changes)
        elif d < radius:
            _worsen(graph, road_id, RoadStatus.DAMAGED, skip, changes)
    return changes


def river_distance(graph: Graph, road_id: str, river) -> float:
    road = graph.roads[road_id]
    a, b = graph.nodes[road.source], graph.nodes[road.target]
    pts = [(a.x_km, a.y_km), *road.via, (b.x_km, b.y_km)]
    best = float('inf')
    for i in range(len(pts) - 1):
        for j in range(len(river) - 1):
            # Yol parçası ile nehir parçası arasındaki en kısa uzaklık (uç noktalardan, kesişme ayrıca).
            p, q, r, s = pts[i], pts[i + 1], river[j], river[j + 1]
            if _intersects(p, q, r, s):
                return 0.0
            best = min(best, _segment_distance(*p, *r, *s), _segment_distance(*q, *r, *s),
                       _segment_distance(*r, *p, *q), _segment_distance(*s, *p, *q))
    return best


def _intersects(p, q, r, s):
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    d1, d2, d3, d4 = cross(r, s, p), cross(r, s, q), cross(p, q, r), cross(p, q, s)
    return (d1 > 0) != (d2 > 0) and (d3 > 0) != (d4 > 0)


def flood_changes(graph: Graph, river, flood: Flood, *, skip=frozenset()) -> dict[str, str]:
    if not river or len(river) < 2:
        raise ValidationError('Bu haritada nehir yok; sel yalnız nehirli haritalarda kullanılabilir.')
    changes = {}
    for road_id in sorted(graph.roads):
        road = graph.roads[road_id]
        d = river_distance(graph, road_id, river)
        if road.road_type == 'bridge':
            if flood.level >= 0.7:
                _worsen(graph, road_id, RoadStatus.CLOSED, skip, changes)
            elif flood.level >= 0.4:
                _worsen(graph, road_id, RoadStatus.DAMAGED, skip, changes)
            continue
        if d < flood.close_km:
            _worsen(graph, road_id, RoadStatus.CLOSED, skip, changes)
        elif d < flood.damage_km:
            _worsen(graph, road_id, RoadStatus.DAMAGED, skip, changes)
    return changes


def landslide_changes(graph: Graph, slide: Landslide, *, skip=frozenset()) -> dict[str, str]:
    changes = {}
    for road_id in sorted(graph.roads):
        if road_distance(graph, road_id, slide.x_km, slide.y_km) < slide.radius_km:
            _worsen(graph, road_id, RoadStatus.CLOSED, skip, changes)
    return changes


def build(kind: str, params: dict):
    """Arayüz/oturum parametrelerinden afet nesnesi üret."""
    if kind not in KINDS:
        raise ValidationError(f'Afet türü {", ".join(KINDS)} olmalıdır.')
    if not isinstance(params, dict):
        raise ValidationError('Afet parametreleri bir nesne olmalıdır.')
    try:
        if kind == 'deprem':
            return Earthquake(params['x_km'], params['y_km'], params.get('radius_km', 4.0), params.get('severity', 0.7),
                              params.get('seed', 0))
        if kind == 'yangin':
            return Fire(params['x_km'], params['y_km'], params.get('start_radius_km', 0.6),
                        params.get('growth_km_per_min', 0.06), params.get('max_radius_km', 3.0))
        if kind == 'sel':
            return Flood(params.get('level', 0.6))
        return Landslide(params['x_km'], params['y_km'], params.get('radius_km', 0.7))
    except KeyError as error:
        raise ValidationError(f'{LABELS[kind]} için {error.args[0]} gerekir.') from None
    except TypeError as error:
        raise ValidationError(f'{LABELS[kind]}: geçersiz parametre ({error}).') from None


def changes_for(kind, hazard, graph, river, elapsed_min=0.0, skip=frozenset()):
    if kind == 'deprem':
        return earthquake_changes(graph, hazard, skip=skip)
    if kind == 'yangin':
        return fire_changes(graph, hazard, elapsed_min, skip=skip)
    if kind == 'sel':
        return flood_changes(graph, river, hazard, skip=skip)
    return landslide_changes(graph, hazard, skip=skip)
