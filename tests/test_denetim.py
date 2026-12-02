"""9. hafta: simülasyonun bağımsız denetimi (rastgele yol olaylarıyla değişmezler).

Her adımda bağımsız bir Dijkstra (bu dosyadaki ref_distance) ile şunlar kontrol edilir:
  * düğümde bekleyen her aracın kalan rotası güncel yol durumlarında en kısa rotadır;
  * "rota yok" durumundaki araç için gerçekten yol yoktur;
  * teslim + araçta + atanmamış = ihtiyaç, negatif miktar yoktur;
  * zaman geri gitmez, varış zamanı sonradan değişmez, hiçbir araç kapalı yola girmez;
  * teslim edilen koli olay kayıtlarının toplamına eşittir.
Senaryolar: 5 ağ, rastgele filo ve görevler, 4 atama politikası, rastgele kapama/hasar/açma.
"""

import heapq
from pathlib import Path
import random
import unittest

from ayros.assignment import DispatchInput, PartialPolicy, Task, Vehicle, load_dispatch
from ayros.model import NodeType
from ayros.scenario import load_scenario
from ayros.simulation import Simulation

ROOT = Path(__file__).resolve().parents[1]
NETWORKS = ('bolgesel_ag.json', 'hafta3_genis_ag.json', 'hafta8_kismi_ag.json', 'hafta7_mikro_ag.json', 'hafta2_senaryo.json',
            'egitim_kasaba.json', 'sehir_izgara.json', 'dag_koyleri.json', 'nehir_deltasi.json')
POLICIES = (('greedy', PartialPolicy()), ('optimal', PartialPolicy()), ('greedy', PartialPolicy(True)),
            ('greedy', PartialPolicy(True, 0.5)))


def ref_distance(graph, statuses, source, target, factor=2.0):
    adjacency = {}
    for road in graph.roads.values():
        status = statuses[road.id]
        if status == 'closed':
            continue
        cost = road.travel_time_min * (factor if status == 'damaged' else 1)
        adjacency.setdefault(road.source, []).append((road.target, cost))
        adjacency.setdefault(road.target, []).append((road.source, cost))
    best, queue = {source: 0.0}, [(0.0, source)]
    while queue:
        d, node = heapq.heappop(queue)
        if node == target:
            return d
        if d > best[node]:
            continue
        for neighbor, cost in adjacency.get(node, ()):
            if d + cost < best.get(neighbor, float('inf')):
                best[neighbor] = d + cost
                heapq.heappush(queue, (d + cost, neighbor))
    return None


def path_cost(graph, statuses, path, factor=2.0):
    total = 0.0
    for a, b in zip(path, path[1:]):
        costs = [r.travel_time_min * (factor if statuses[r.id] == 'damaged' else 1) for r in graph.roads.values()
                 if {r.source, r.target} == {a, b} and statuses[r.id] != 'closed']
        if not costs:
            return None
        total += min(costs)
    return total


def random_dispatch(graph, rng):
    centers = sorted(n.id for n in graph.nodes.values() if n.node_type == NodeType.AID_CENTER)
    targets = sorted(n.id for n in graph.nodes.values() if n.node_type == NodeType.DISASTER_AREA)
    vehicles, tasks = [], []
    for service in ('logistics', 'medical', 'rescue'):
        for _ in range(rng.randint(0, 5 if service == 'logistics' else 2)):
            capacity = rng.choice([20, 50, 80, 120, 200]) if service == 'logistics' else 1
            vehicles.append(Vehicle(f'X{len(vehicles) + 1}', rng.choice(centers), capacity, rng.random() < 0.85, service))
    for target in targets:
        for service in ('logistics', 'medical', 'rescue'):
            if rng.random() < (0.8 if service == 'logistics' else 0.3):
                quantity = rng.randint(10, 150) if service == 'logistics' else 1
                tasks.append(Task(f'{target}-{service[0]}', target, service, quantity, rng.randint(1, 5)))
    return DispatchInput(tuple(vehicles), {}, tuple(tasks))


class SimulationAuditTests(unittest.TestCase):
    def audit(self, graph, fleet, method, partial, seed):
        rng = random.Random(seed)
        sim = Simulation(graph, fleet, method=method, partial=partial)
        state, previous_time, arrivals = sim.snapshot(), 0.0, {}
        road_ids = sorted(graph.roads)
        for _ in range(5000):
            self.check(graph, state, previous_time, arrivals)
            previous_time = state['time_min']
            if rng.random() < 0.35:
                occupied = {v['edge_id'] for v in state['vehicles'] if v['edge_id']}
                picks = rng.sample(road_ids, min(rng.choice([1, 2, 5, 15]), len(road_ids)))
                changes = {r: rng.choice(['open', 'damaged', 'closed', 'closed']) for r in picks if r not in occupied}
                if changes:
                    state = sim.change_roads(changes)
                    self.check(graph, state, previous_time, arrivals)
            if not state['can_advance']:
                break
            state = sim.step()
        else:
            self.fail('Simülasyon bitmedi')
        statuses = {r: graph.roads[r].status.value for r in graph.roads}
        for event in state['events']:
            if event['kind'] == 'roads_changed':
                statuses.update(event['changes'])
            if event['kind'] == 'departed':
                self.assertNotEqual(statuses[event['road_id']], 'closed', event)

    def check(self, graph, state, previous_time, arrivals):
        self.assertGreaterEqual(state['time_min'], previous_time - 1e-9)
        for task in state['tasks']:
            done = task['delivered'] if task['service'] == 'logistics' else int(task['team_arrived'])
            self.assertEqual(done + task['reserved'] + task['unassigned'], task['requested'], task)
            self.assertGreaterEqual(min(task['reserved'], task['unassigned']), 0, task)
        roads = state['roads']
        targets = {t['id']: t['target'] for t in state['tasks']}
        for v in state['vehicles']:
            if v['status'] == 'arrived':
                self.assertEqual(arrivals.setdefault(v['id'], v['arrival_at']), v['arrival_at'])
            if v['status'] == 'ready' and v['edge_id'] is None:
                best = ref_distance(graph, roads, v['node'], v['remaining_path'][-1])
                self.assertIsNotNone(best)
                self.assertAlmostEqual(path_cost(graph, roads, v['remaining_path']), best, places=6, msg=v['id'])
            if v['status'] == 'blocked' and v['edge_id'] is None:
                self.assertIsNone(ref_distance(graph, roads, v['node'], targets[v['task_id']]), v['id'])
        delivered = sum(e['quantity'] for e in state['events'] if e['kind'] in ('delivered', 'partially_delivered'))
        self.assertEqual(delivered, state['logistics']['delivered'])

    def test_regional_fleet_under_random_road_events(self):
        graph = load_scenario(ROOT / 'data/bolgesel_ag.json').graph
        fleet = load_dispatch(ROOT / 'data/gorev_senaryosu_12_arac.json', graph)
        for seed in range(24):
            method, partial = POLICIES[seed % 4]
            with self.subTest(seed=seed, method=method, partial=partial):
                self.audit(graph, fleet, method, partial, seed)

    def test_random_fleets_on_all_networks(self):
        for seed in range(30):
            rng = random.Random(1000 + seed)
            graph = load_scenario(ROOT / 'data' / NETWORKS[seed % len(NETWORKS)]).graph
            fleet = random_dispatch(graph, rng)
            method, partial = POLICIES[seed % 4]
            with self.subTest(seed=seed, network=NETWORKS[seed % len(NETWORKS)]):
                self.audit(graph, fleet, method, partial, 10000 + seed)

    def test_astar_and_dijkstra_give_same_arrival_times(self):
        for seed in range(15):
            rng = random.Random(500 + seed)
            graph = load_scenario(ROOT / 'data' / NETWORKS[seed % len(NETWORKS)]).graph
            fleet = random_dispatch(graph, rng)
            results = []
            for algorithm in ('astar', 'dijkstra'):
                sim = Simulation(graph, fleet, algorithm=algorithm)
                state = sim.snapshot()
                while state['can_advance']:
                    state = sim.step()
                results.append({v['id']: v['arrival_at'] for v in state['vehicles']})
            for vehicle, time in results[0].items():
                other = results[1][vehicle]
                self.assertEqual(time is None, other is None)
                if time is not None:
                    self.assertAlmostEqual(time, other, places=6)


class ImprovementRerouteTests(unittest.TestCase):
    """Hata düzeltmesi: açılan/onarılan yol, onu kullanmayan araca da daha kısa rota verebilir."""

    def setUp(self):
        self.graph = load_scenario(ROOT / 'data/hafta8_kismi_ag.json').graph
        self.fleet = load_dispatch(ROOT / 'data/hafta8_tek_bolge.json', self.graph)

    def test_reopened_road_is_used_by_vehicle_already_rerouted_away(self):
        sim = Simulation(self.graph, self.fleet, partial=PartialPolicy(True))
        sim.change_roads({'R3': 'closed'})          # V-UZAK: H1-K-J-A (12 dk)
        state = sim.step()                           # V-YAKIN A'da (2. dk), V-UZAK H1→K yolunda
        far = next(v for v in state['vehicles'] if v['id'] == 'V-UZAK')
        self.assertEqual(far['remaining_path'], ['H1', 'K', 'J', 'A'])
        sim.change_roads({'R3': 'open'})             # Kısa yol yeniden açıldı
        while state['can_advance']:
            state = sim.step()
        far = next(v for v in state['vehicles'] if v['id'] == 'V-UZAK')
        self.assertEqual(far['arrival_at'], 10)     # Düzeltme öncesi 12 dk idi
        changes = [e for e in state['events'] if e['kind'] == 'route_changed' and e['vehicle_id'] == 'V-UZAK']
        self.assertEqual(changes[-1]['new_path'], ['K', 'A'])

    def test_irrelevant_improvement_does_not_create_reroutes(self):
        sim = Simulation(self.graph, self.fleet, partial=PartialPolicy(True))
        sim.change_roads({'R6': 'damaged'})          # B tarafı, kimsenin rotasında değil
        state = sim.step()
        sim.change_roads({'R6': 'open'})
        while state['can_advance']:
            state = sim.step()
        self.assertFalse([e for e in state['events'] if e['kind'] == 'route_changed'])
        self.assertEqual({v['id']: v['arrival_at'] for v in state['vehicles']}, {'V-YAKIN': 2, 'V-UZAK': 10})


if __name__ == '__main__':
    unittest.main()
