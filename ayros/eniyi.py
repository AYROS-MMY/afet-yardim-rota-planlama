"""Açgözlü atamanın optimuma uzaklığını ölçmek için kesin (optimal) atama.

Bu modül sistemin kararlarını değiştirmez; yalnız değerlendirme içindir.
Kurallar açgözlü atamayla aynıdır: her araç en fazla bir görev alır, araç
yalnız kendi hizmet türüne atanır, kapasite talebi karşılamalıdır (talep
bölünmez), araç müsait olmalı ve hedefe rota bulunmalıdır. Bu kurallar altında
problem iki parçalı (görev × araç) ağırlıklı eşleştirmedir ve Macar yöntemiyle
(Kuhn, 1955) kesin olarak çözülür.

Amaçlar (sözlüksel):
  koli    : önce karşılanan talep (koli / ekip), eşitlikte toplam varış süresi en az
  oncelik : önce aciliyet × talep toplamı, eşitlikte toplam varış süresi en az
"""

from dataclasses import dataclass

from .assignment import DispatchInput, Task, Vehicle
from .macar import hungarian_max
from .model import Graph, NodeType, ValidationError
from .routing import CostModel, find_shortest_path

OBJECTIVES = ('koli', 'oncelik')
_SCALE = 1_000_000.0  # Süre toplamı bu değerin çok altında kaldığı sürece amaç sözlükseldir.


@dataclass(frozen=True)
class OptimalEntry:
    task: Task
    vehicle: Vehicle | None
    time_min: float | None


def optimal_assignment(graph: Graph, dispatch: DispatchInput, *, objective: str = 'koli',
                       cost_model: CostModel | None = None, algorithm: str = 'astar') -> tuple[OptimalEntry, ...]:
    """Açgözlü atamayla aynı kurallar altında kesin en iyi atama."""
    if objective not in OBJECTIVES:
        raise ValidationError(f'Amaç {", ".join(OBJECTIVES)} olmalıdır.')
    dispatch.validate(graph)
    if dispatch.tasks is None:
        raise ValidationError('Optimal karşılaştırma görev şemasıyla (schema_version 2) çalışır.')
    model = cost_model or CostModel()
    centers = sorted(n.id for n in graph.nodes.values() if n.node_type == NodeType.AID_CENTER)
    times = {}
    for target in sorted({t.target for t in dispatch.tasks}):
        for center in centers:
            route = find_shortest_path(graph, center, target, cost_model=model, algorithm=algorithm)
            times[center, target] = route.cost_min if route.found else None
    entries = []
    for service in sorted({t.service for t in dispatch.tasks}):
        tasks = sorted((t for t in dispatch.tasks if t.service == service), key=lambda t: t.id)
        vehicles = sorted((v for v in dispatch.vehicles if v.service == service and v.available), key=lambda v: v.id)
        weights = []
        for task in tasks:
            row = []
            for vehicle in vehicles:
                time = times[vehicle.center, task.target]
                if time is None or vehicle.capacity < task.quantity:
                    row.append(None)
                    continue
                value = task.quantity * (task.urgency if objective == 'oncelik' else 1)
                row.append(value * _SCALE - time)
            weights.append(row)
        match = hungarian_max(weights) if tasks and vehicles else [None] * len(tasks)
        for task, column in zip(tasks, match):
            vehicle = vehicles[column] if column is not None else None
            entries.append(OptimalEntry(task, vehicle, times[vehicle.center, task.target] if vehicle else None))
    return tuple(sorted(entries, key=lambda e: e.task.id))


def summarize(pairs):
    """[(görev, araç veya None, süre veya None)] → karşılaştırma ölçütleri."""
    logistics = [(t, v, s) for t, v, s in pairs if t.service == 'logistics']
    teams = [(t, v, s) for t, v, s in pairs if t.service != 'logistics']
    served = [(t, v, s) for t, v, s in pairs if v is not None]
    total_weight = sum(t.urgency * t.quantity for t, _, _ in logistics)
    covered_weight = sum(t.urgency * t.quantity for t, v, _ in logistics if v is not None)
    urgent = [(t, v) for t, v, _ in pairs if t.urgency == 5]
    return {
        'atanan_gorev': len(served), 'toplam_gorev': len(pairs),
        'planlanan_koli': sum(t.quantity for t, v, _ in logistics if v is not None),
        'toplam_koli': sum(t.quantity for t, _, _ in logistics),
        'atanan_ekip': sum(1 for _, v, _ in teams if v is not None), 'toplam_ekip': len(teams),
        'aciliyet5_atanan': sum(1 for _, v in urgent if v is not None), 'aciliyet5_toplam': len(urgent),
        'aciliyet_agirlikli_kapsama_yuzde': round(100 * covered_weight / total_weight, 1) if total_weight else None,
        'ortalama_varis_dk': round(sum(s for _, _, s in served) / len(served), 3) if served else None,
        'en_gec_varis_dk': round(max(s for _, _, s in served), 3) if served else None,
        'atamalar': {t.id: (v.id if v else None) for t, v, _ in sorted(pairs, key=lambda x: x[0].id)},
    }
