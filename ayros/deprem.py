"""Mekânsal olarak kümelenmiş hasar: deprem merkezli yol hasarı modeli.

Rastgele yol kapanmalarından farklı olarak gerçek afetlerde hasar bir merkez
etrafında yoğunlaşır. Bu model her yol için, yolun deprem merkezine en yakın
noktasının uzaklığı d ile yakınlık t = 1 - d/R (R: etki yarıçapı) hesaplar ve

  kapanma olasılığı  = şiddet × t²            (köprülerde × 1,5, en fazla 1)
  hasar olasılığı    = min(1, 1,5 × şiddet × t)

ile yolun durumunu belirler. Her yol için rastgele sayı (tohum, yol kimliği)
çiftinden üretilir; aynı deprem her zaman aynı hasarı verir. Hasar yalnız
kötüleştirir (açık → hasarlı/kapalı, hasarlı → kapalı). Etki yarıçapı dışındaki
yollar değişmez. Katsayılar modelleme varsayımıdır, sismik bir hesap değildir.
"""

from dataclasses import dataclass
from math import hypot, isfinite
import random

from .model import Graph, RoadStatus, ValidationError

BRIDGE_FACTOR = 1.5


@dataclass(frozen=True)
class Earthquake:
    x_km: float
    y_km: float
    radius_km: float = 4.0
    severity: float = 0.7
    seed: int = 0

    def __post_init__(self):
        for name in ('x_km', 'y_km', 'radius_km', 'severity'):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
                raise ValidationError(f'Deprem {name} sonlu bir sayı olmalıdır.')
        if not 0 < self.radius_km <= 50:
            raise ValidationError('Deprem etki yarıçapı 0–50 km arasında olmalıdır.')
        if not 0 < self.severity <= 1:
            raise ValidationError('Deprem şiddeti 0 ile 1 arasında olmalıdır (0 hariç).')
        if isinstance(self.seed, bool) or not isinstance(self.seed, int):
            raise ValidationError('Deprem tohumu tam sayı olmalıdır.')


def _segment_distance(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    length2 = dx * dx + dy * dy
    t = 0.0 if length2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / length2))
    return hypot(px - (ax + t * dx), py - (ay + t * dy))


def road_distance(graph: Graph, road_id: str, x: float, y: float) -> float:
    """Noktanın yol geometrisine (ara noktalar dahil) en kısa uzaklığı, km."""
    road = graph.roads[road_id]
    a, b = graph.nodes[road.source], graph.nodes[road.target]
    points = [(a.x_km, a.y_km), *road.via, (b.x_km, b.y_km)]
    return min(_segment_distance(x, y, *points[i], *points[i + 1]) for i in range(len(points) - 1))


def earthquake_changes(graph: Graph, quake: Earthquake, *, skip=frozenset()) -> dict[str, str]:
    """Depremin yol durumlarına etkisi: {yol: 'damaged'|'closed'} (yalnız değişenler).

    skip: değiştirilmeyecek yollar (ör. üzerinde araç bulunan yollar).
    """
    if not isinstance(quake, Earthquake):
        raise ValidationError('Deprem bir Earthquake nesnesi olmalıdır.')
    changes = {}
    for road_id in sorted(graph.roads):
        road = graph.roads[road_id]
        if road_id in skip or road.status == RoadStatus.CLOSED:
            continue
        distance = road_distance(graph, road_id, quake.x_km, quake.y_km)
        if distance >= quake.radius_km:
            continue
        t = 1 - distance / quake.radius_km
        p_close = quake.severity * t * t * (BRIDGE_FACTOR if road.road_type == 'bridge' else 1)
        p_damage = 1.5 * quake.severity * t
        u = random.Random(f'{quake.seed}-{road_id}').random()
        if u < min(1.0, p_close):
            changes[road_id] = RoadStatus.CLOSED.value
        elif u < min(1.0, p_damage) and road.status == RoadStatus.OPEN:
            changes[road_id] = RoadStatus.DAMAGED.value
    return changes
