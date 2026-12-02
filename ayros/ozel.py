"""Kullanıcının arayüzde kurduğu senaryoyu (taslak) motorun senaryo ve filo biçimine çevirir.

Taslak biçimi (arayüzün editörü üretir; elle de yazılabilir):

    {"name": "Benim senaryom",
     "nodes": [{"id": "H1", "type": "hub", "name": "Depo", "x": 1, "y": 1},
               {"id": "A1", "type": "area", "name": "Okul", "x": 5, "y": 3,
                "urgency": 4, "affected": 200, "injured": 20, "koli": 80, "medical": true, "rescue": false},
               {"id": "K1", "type": "junction", "x": 3, "y": 2}],
     "roads": [{"a": "H1", "b": "K1", "type": "main", "status": "open"}, ...],
     "vehicles": [{"center": "H1", "service": "logistics", "capacity": 100}, ...],
     "river": [[x, y], ...]}            # isteğe bağlı

Yol uzunluğu iki nokta arasındaki düz mesafedir; süre yol türünün hızından hesaplanır
(ana yol 60, ara yol 40, sokak 25, köprü 30 km/sa). Bütün sonuç, hazır senaryolarla aynı
doğrulamadan (scenario_from_dict, dispatch_from_dict) geçer.
"""

from math import hypot, isfinite

from .assignment import dispatch_from_dict
from .model import ValidationError
from .scenario import scenario_from_dict

SPEED = {'main': 60, 'secondary': 40, 'local': 25, 'bridge': 30}
TYPES = {'hub': 'aid_center', 'area': 'disaster_area', 'junction': 'intersection'}
PREFIX = {'logistics': 'V', 'medical': 'S', 'rescue': 'K'}
LIMITS = {'nodes': 200, 'roads': 400, 'vehicles': 60}


def _num(value, what, low, high):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value) or not low <= value <= high:
        raise ValidationError(f'{what} {low}–{high} arasında bir sayı olmalıdır.')
    return value


def _int(value, what, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValidationError(f'{what} {low}–{high} arasında bir tam sayı olmalıdır.')
    return value


def build_custom(draft) -> tuple[dict, dict]:
    """Taslaktan (senaryo, filo) sözlüklerini üret; hata varsa anlaşılır ValidationError."""
    if not isinstance(draft, dict):
        raise ValidationError('Senaryo taslağı bir nesne olmalıdır.')
    nodes, roads, vehicles = draft.get('nodes'), draft.get('roads', []), draft.get('vehicles')
    for key, value in (('nodes', nodes), ('roads', roads), ('vehicles', vehicles)):
        if not isinstance(value, list):
            raise ValidationError(f'{key} bir liste olmalıdır.')
        if len(value) > LIMITS[key]:
            raise ValidationError(f'En çok {LIMITS[key]} {key} eklenebilir.')
    name = draft.get('name') or 'Kendi senaryom'
    if not isinstance(name, str) or len(name) > 80:
        raise ValidationError('Senaryo adı en çok 80 karakterlik bir metin olmalıdır.')

    out_nodes, tasks, kinds, points = [], [], {}, {}
    for item in nodes:
        if not isinstance(item, dict):
            raise ValidationError('Her nokta bir nesne olmalıdır.')
        node_id, kind = item.get('id'), item.get('type')
        if not isinstance(node_id, str) or not node_id.strip() or len(node_id) > 20:
            raise ValidationError('Her noktanın kısa bir kimliği olmalıdır.')
        if node_id in kinds:
            raise ValidationError(f'{node_id} kimliği iki kez kullanılmış.')
        if kind not in TYPES:
            raise ValidationError(f'{node_id}: tür depo, afet noktası veya kavşak olmalıdır.')
        x, y = _num(item.get('x'), f'{node_id} x', -100, 100), _num(item.get('y'), f'{node_id} y', -100, 100)
        label = item.get('name') or node_id
        if not isinstance(label, str) or len(label) > 60:
            raise ValidationError(f'{node_id}: ad en çok 60 karakter olmalıdır.')
        record = {'id': node_id, 'name': label, 'node_type': TYPES[kind], 'x_km': float(x), 'y_km': float(y)}
        if kind == 'area':
            urgency = _int(item.get('urgency', 3), f'{node_id} aciliyeti', 1, 5)
            affected = _int(item.get('affected', 100), f'{node_id} afetzede sayısı', 1, 1_000_000)
            injured = _int(item.get('injured', 0), f'{node_id} yaralı sayısı', 0, affected)
            koli = _int(item.get('koli', 0), f'{node_id} koli ihtiyacı', 0, 100_000)
            record.update(affected_count=affected, injured_count=injured, urgency_level=urgency)
            if koli:
                tasks.append({'id': f'{node_id}-L', 'target': node_id, 'service': 'logistics', 'quantity': koli,
                              'urgency': urgency})
            for flag, service, suffix in (('medical', 'medical', 'S'), ('rescue', 'rescue', 'K')):
                if item.get(flag, False) is True:
                    tasks.append({'id': f'{node_id}-{suffix}', 'target': node_id, 'service': service, 'quantity': 1,
                                  'urgency': urgency})
                elif item.get(flag, False) is not False:
                    raise ValidationError(f'{node_id}: {flag} true/false olmalıdır.')
        kinds[node_id] = kind
        points[node_id] = (x, y)
        out_nodes.append(record)
    if 'hub' not in kinds.values():
        raise ValidationError('En az bir depo (yardım merkezi) ekleyin.')
    if 'area' not in kinds.values():
        raise ValidationError('En az bir afet noktası ekleyin.')
    if not tasks:
        raise ValidationError('Afet noktalarından en az birine ihtiyaç girin (koli, sağlık ekibi veya kurtarma ekibi).')

    out_roads, pairs = [], set()
    for index, item in enumerate(roads, start=1):
        if not isinstance(item, dict):
            raise ValidationError('Her yol bir nesne olmalıdır.')
        a, b = item.get('a'), item.get('b')
        if a not in kinds or b not in kinds:
            raise ValidationError(f'{index}. yol olmayan bir noktaya bağlanmış.')
        if a == b:
            raise ValidationError(f'{index}. yol bir noktayı kendisine bağlıyor.')
        pair = frozenset((a, b))
        if pair in pairs:
            raise ValidationError(f'{a} ile {b} arasında iki yol var; birini silin.')
        pairs.add(pair)
        road_type, status = item.get('type', 'secondary'), item.get('status', 'open')
        if road_type not in SPEED:
            raise ValidationError(f'{index}. yol: tür ana yol, ara yol, sokak veya köprü olmalıdır.')
        if status not in ('open', 'damaged', 'closed'):
            raise ValidationError(f'{index}. yol: durum açık, hasarlı veya kapalı olmalıdır.')
        distance = max(0.05, round(hypot(points[a][0] - points[b][0], points[a][1] - points[b][1]), 2))
        out_roads.append({'id': f'R{index}', 'source': a, 'target': b, 'distance_km': distance,
                          'travel_time_min': round(distance / SPEED[road_type] * 60, 2), 'status': status,
                          'road_type': road_type})

    out_vehicles, counters = [], {}
    for item in vehicles:
        if not isinstance(item, dict):
            raise ValidationError('Her araç bir nesne olmalıdır.')
        center, service = item.get('center'), item.get('service', 'logistics')
        if kinds.get(center) != 'hub':
            raise ValidationError('Araçlar yalnız depolara (yardım merkezlerine) yerleştirilebilir.')
        if service not in PREFIX:
            raise ValidationError('Araç türü lojistik, sağlık veya kurtarma olmalıdır.')
        capacity = _int(item.get('capacity', 100), 'Araç kapasitesi', 1, 10_000) if service == 'logistics' else 1
        counters[service] = counters.get(service, 0) + 1
        out_vehicles.append({'id': f'{PREFIX[service]}{counters[service]}', 'center': center, 'capacity': capacity,
                             'available': item.get('available', True) is not False, 'service': service})
    if not out_vehicles:
        raise ValidationError('En az bir araç ekleyin (bir depoyu seçip “Araç ekle”).')

    river = draft.get('river') or []
    scenario = {'schema_version': 1, 'directed': False, 'coordinate_system': 'cartesian_km', 'name': name,
                'description': 'Arayüzde kullanıcının kurduğu senaryo.', 'nodes': out_nodes, 'roads': out_roads}
    if river:
        scenario['river'] = river
    fleet = {'schema_version': 2, 'vehicles': out_vehicles, 'tasks': tasks}
    graph = scenario_from_dict(scenario).graph  # aynı doğrulama
    dispatch_from_dict(fleet, graph)
    return scenario, fleet
