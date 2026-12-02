"""9. hafta ek haritaları: dört farklı yerleşim tipi ve filoları.

    py -3 scripts/harita_uret.py

Üretilen dosyalar (data/):
  egitim_kasaba.json / egitim_kasaba_filo.json   Yeşilköy: adlandırılmış yerlerle küçük, anlaşılır kasaba
  sehir_izgara.json  / sehir_izgara_filo.json    Izgara düzenli şehir merkezi: çok alternatif yol
  dag_koyleri.json   / dag_koyleri_filo.json     Dağ köyleri: kıvrımlı, az alternatifli yollar
  nehir_deltasi.json / nehir_deltasi_filo.json   Nehir deltası: iki yaka, köprüler, taşkına açık kıyı yolları

Mesafeler yol geometrisinden, süreler yol türü hızından hesaplanır (ana 60, tali 40,
yerel 25, köprü 30 km/sa). Dosyalar belirlenimcidir; betik her çalıştığında aynı içeriği üretir.
Bütün haritalar sentetiktir; gerçek bir yeri temsil etmez.
"""

import json
from math import hypot
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEED = {'main': 60, 'secondary': 40, 'local': 25, 'bridge': 30}


class Builder:
    def __init__(self, name, description):
        self.name, self.description = name, description
        self.nodes, self.roads, self.river = [], [], []
        self.pos = {}

    def center(self, id_, name, x, y):
        self._node(id_, name, 'aid_center', x, y)

    def area(self, id_, name, x, y, urgency, affected, injured):
        self._node(id_, name, 'disaster_area', x, y, affected_count=affected, injured_count=injured, urgency_level=urgency)

    def junction(self, id_, name, x, y):
        self._node(id_, name, 'intersection', x, y)

    def _node(self, id_, name, kind, x, y, **extra):
        self.nodes.append({'id': id_, 'name': name, 'node_type': kind, 'x_km': x, 'y_km': y, **extra})
        self.pos[id_] = (x, y)

    def road(self, a, b, kind='secondary', status='open', via=()):
        pts = [self.pos[a], *via, self.pos[b]]
        length = sum(hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(pts, pts[1:]))
        distance = round(length + 0.005, 2)
        item = {'id': f'R{len(self.roads) + 1}', 'source': a, 'target': b, 'distance_km': distance,
                'travel_time_min': round(distance / SPEED[kind] * 60, 2), 'status': status, 'road_type': kind}
        if via:
            item['via'] = [list(p) for p in via]
        self.roads.append(item)
        return item['id']

    def dump(self, path):
        data = {'schema_version': 1, 'directed': False, 'coordinate_system': 'cartesian_km',
                'name': self.name, 'description': self.description, 'nodes': self.nodes, 'roads': self.roads}
        if self.river:
            data['river'] = [list(p) for p in self.river]
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def fleet(path, vehicles, tasks):
    data = {'schema_version': 2,
            'vehicles': [{'id': v[0], 'center': v[1], 'capacity': v[2], 'available': v[3], 'service': v[4]} for v in vehicles],
            'tasks': [{'id': t[0], 'target': t[1], 'service': t[2], 'quantity': t[3], 'urgency': t[4]} for t in tasks]}
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def egitim():
    b = Builder('Yeşilköy kasabası (eğitim haritası)',
                'Adlandırılmış yerlerle küçük bir kasaba. Batıda AFAD deposu, doğuda devlet hastanesi; ortadan '
                'geçen dere iki köprüyle aşılır. Sistemi ilk kez tanımak için hazırlanmıştır.')
    b.river = [(4.4, -0.6), (4.2, 2.0), (4.5, 4.5), (4.3, 7.6)]
    b.center('H1', 'AFAD lojistik deposu', 0.6, 1.2)
    b.center('H2', 'Devlet hastanesi', 9.0, 6.0)
    b.area('A1', 'Okul bahçesi (toplanma alanı)', 1.4, 6.0, 4, 300, 15)
    b.area('A2', 'Pazar yeri', 5.6, 3.2, 5, 420, 60)
    b.area('A3', 'Sanayi sitesi', 8.6, 1.0, 3, 150, 25)
    b.area('A4', 'Yamaç mahallesi', 6.8, 6.6, 5, 220, 40)
    for id_, name, x, y in (('K1', 'Belediye meydanı', 2.0, 3.4), ('K2', 'İstasyon', 3.2, 1.2),
                            ('K3', 'Eski köprü batı', 3.7, 3.6), ('K4', 'Eski köprü doğu', 5.0, 3.6),
                            ('K5', 'Yeni köprü batı', 3.8, 6.0), ('K6', 'Yeni köprü doğu', 5.0, 6.0),
                            ('K7', 'Çarşı kavşağı', 7.0, 3.4), ('K8', 'Lise kavşağı', 2.6, 5.0),
                            ('K9', 'Sanayi girişi', 7.6, 1.6), ('K10', 'Hastane kavşağı', 8.2, 4.8),
                            ('K11', 'Güney köprüsü batı', 3.6, 0.6), ('K12', 'Güney köprüsü doğu', 5.2, 0.6)):
        b.junction(id_, name, x, y)
    b.road('H1', 'K2', 'main'); b.road('H1', 'K1', 'secondary'); b.road('K2', 'K1', 'local')
    b.road('K1', 'K3', 'main'); b.road('K3', 'K4', 'bridge'); b.road('K4', 'A2', 'main')
    b.road('A2', 'K7', 'main'); b.road('K7', 'K10', 'secondary'); b.road('K10', 'H2', 'main')
    b.road('K1', 'K8', 'local'); b.road('K8', 'A1', 'local'); b.road('K8', 'K5', 'secondary')
    b.road('K5', 'K6', 'bridge'); b.road('K6', 'A4', 'secondary'); b.road('A4', 'K10', 'local')
    b.road('A4', 'H2', 'secondary'); b.road('K6', 'A2', 'local', via=((5.4, 4.6),))
    b.road('K7', 'K9', 'secondary'); b.road('K9', 'A3', 'local'); b.road('A3', 'K10', 'local', via=((8.9, 2.8),))
    b.road('K2', 'K11', 'local'); b.road('K11', 'K12', 'bridge'); b.road('K12', 'K9', 'secondary')
    b.road('A1', 'K5', 'local')
    b.dump(ROOT / 'data/egitim_kasaba.json')
    fleet(ROOT / 'data/egitim_kasaba_filo.json',
          [('V1', 'H1', 150, True, 'logistics'), ('V2', 'H1', 80, True, 'logistics'), ('V3', 'H2', 100, True, 'logistics'),
           ('S1', 'H2', 1, True, 'medical'), ('S2', 'H2', 1, True, 'medical'), ('K1', 'H1', 1, True, 'rescue')],
          [('A2-L', 'A2', 'logistics', 140, 5), ('A4-L', 'A4', 'logistics', 90, 5), ('A1-L', 'A1', 'logistics', 70, 4),
           ('A3-L', 'A3', 'logistics', 60, 3), ('A2-S', 'A2', 'medical', 1, 5), ('A4-S', 'A4', 'medical', 1, 4),
           ('A4-K', 'A4', 'rescue', 1, 5)])


def sehir():
    b = Builder('Izgara şehir merkezi',
                'Düzenli sokak ızgarası: iki bulvar (ana yol), ara sokaklar (yerel). Çok sayıda alternatif yol '
                'vardır; yangın veya tek yol kapanması genellikle küçük gecikmelere yol açar.')
    cols, rows, step = 8, 6, 1.4
    names = {}
    for r in range(rows):
        for c in range(cols):
            names[(r, c)] = f'G{r}{c}'
    special = {(0, 0): ('center', 'H1', 'Kuzey lojistik deposu'), (5, 7): ('center', 'H2', 'Güney lojistik deposu'),
               (1, 5): ('area', 'A1', 'Üniversite kampüsü', 4, 380, 30), (2, 2): ('area', 'A2', 'Tarihi çarşı', 5, 520, 70),
               (4, 1): ('area', 'A3', 'Konut sitesi', 4, 610, 45), (3, 6): ('area', 'A4', 'Stadyum', 3, 900, 20),
               (5, 4): ('area', 'A5', 'Organize sanayi', 2, 260, 35), (0, 6): ('area', 'A6', 'Huzurevi', 5, 140, 50)}
    for (r, c), node in names.items():
        x, y = round(c * step, 2), round((rows - 1 - r) * step, 2)
        if (r, c) in special:
            s = special[(r, c)]
            names[(r, c)] = s[1]
            if s[0] == 'center':
                b.center(s[1], s[2], x, y)
            else:
                b.area(s[1], s[2], x, y, *s[3:])
        else:
            b.junction(node, f'{r + 1}. sokak / {c + 1}. cadde', x, y)
    damaged = {((1, 1), (1, 2)), ((3, 4), (4, 4)), ((2, 6), (2, 7))}
    for r in range(rows):
        for c in range(cols):
            for dr, dc in ((0, 1), (1, 0)):
                rr, cc = r + dr, c + dc
                if rr >= rows or cc >= cols:
                    continue
                kind = 'main' if (dr == 0 and r == 3) or (dc == 0 and c == 3) else 'local'
                status = 'damaged' if ((r, c), (rr, cc)) in damaged else 'open'
                b.road(names[(r, c)], names[(rr, cc)], kind, status)
    b.dump(ROOT / 'data/sehir_izgara.json')
    fleet(ROOT / 'data/sehir_izgara_filo.json',
          [('V1', 'H1', 150, True, 'logistics'), ('V2', 'H1', 100, True, 'logistics'), ('V3', 'H2', 120, True, 'logistics'),
           ('V4', 'H2', 80, True, 'logistics'), ('V5', 'H2', 200, False, 'logistics'),
           ('S1', 'H1', 1, True, 'medical'), ('S2', 'H2', 1, True, 'medical'), ('K1', 'H2', 1, True, 'rescue')],
          [('A2-L', 'A2', 'logistics', 140, 5), ('A6-L', 'A6', 'logistics', 40, 5), ('A3-L', 'A3', 'logistics', 120, 4),
           ('A1-L', 'A1', 'logistics', 90, 4), ('A4-L', 'A4', 'logistics', 150, 3), ('A5-L', 'A5', 'logistics', 60, 2),
           ('A2-S', 'A2', 'medical', 1, 5), ('A6-S', 'A6', 'medical', 1, 5), ('A3-K', 'A3', 'rescue', 1, 4)])


def dag():
    b = Builder('Dağ köyleri',
                'İlçe merkezinden dağdaki köylere uzanan kıvrımlı, dar yollar. Alternatif yol azdır; tek bir '
                'heyelan bir köyü tamamen koparabilir.')
    b.center('H1', 'İlçe merkezi', 1.0, 1.0)
    b.area('A1', 'Çamlıca köyü', 4.5, 5.5, 4, 180, 12)
    b.area('A2', 'Yaylabaşı köyü', 8.5, 8.0, 5, 120, 20)
    b.area('A3', 'Dereköy', 9.0, 2.5, 3, 210, 8)
    b.area('A4', 'Kayalık mezrası', 2.5, 9.0, 5, 60, 14)
    b.area('A5', 'Pınarbaşı köyü', 6.5, 4.0, 4, 140, 10)
    for id_, name, x, y in (('K1', 'Vadi ağzı', 3.0, 2.0), ('K2', 'Değirmen', 5.5, 1.8), ('K3', 'Geçit', 3.6, 4.0),
                            ('K4', 'Sırt yolu', 6.0, 6.6), ('K5', 'Orman kavşağı', 2.0, 6.5), ('K6', 'Pınar çatağı', 7.6, 5.2)):
        b.junction(id_, name, x, y)
    b.road('H1', 'K1', 'secondary', via=((2.0, 1.2), (2.4, 1.8)))
    b.road('K1', 'K2', 'local', via=((4.0, 1.5), (4.8, 2.1)))
    b.road('K2', 'A3', 'local', via=((7.0, 1.6), (8.0, 2.4)))
    b.road('K1', 'K3', 'local', via=((2.6, 2.8), (3.4, 3.2)))
    b.road('K3', 'A1', 'local', via=((3.2, 4.8), (4.0, 5.0)))
    b.road('K3', 'A5', 'local', via=((4.6, 3.6), (5.6, 4.4)))
    b.road('K2', 'A5', 'local', via=((6.2, 2.6), (6.0, 3.4)))
    b.road('A5', 'K6', 'local', via=((7.2, 4.2),))
    b.road('K6', 'A3', 'local', via=((8.6, 4.4), (8.4, 3.4)))
    b.road('A1', 'K4', 'local', via=((5.0, 6.4),))
    b.road('K6', 'K4', 'local', via=((7.0, 6.2),))
    b.road('K4', 'A2', 'local', via=((6.8, 7.4), (7.8, 7.4)))
    b.road('A1', 'K5', 'local', via=((3.6, 6.2), (2.8, 6.0)))
    b.road('K5', 'A4', 'local', via=((1.6, 7.6), (2.2, 8.2)))
    b.road('H1', 'K5', 'local', via=((0.6, 3.0), (1.4, 4.4), (1.2, 5.6)))
    b.dump(ROOT / 'data/dag_koyleri.json')
    fleet(ROOT / 'data/dag_koyleri_filo.json',
          [('V1', 'H1', 120, True, 'logistics'), ('V2', 'H1', 80, True, 'logistics'), ('V3', 'H1', 60, True, 'logistics'),
           ('V4', 'H1', 60, True, 'logistics'), ('S1', 'H1', 1, True, 'medical'), ('K1', 'H1', 1, True, 'rescue')],
          [('A2-L', 'A2', 'logistics', 70, 5), ('A4-L', 'A4', 'logistics', 40, 5), ('A1-L', 'A1', 'logistics', 90, 4),
           ('A5-L', 'A5', 'logistics', 60, 4), ('A3-L', 'A3', 'logistics', 80, 3), ('A2-S', 'A2', 'medical', 1, 5),
           ('A4-K', 'A4', 'rescue', 1, 5)])


def delta():
    b = Builder('Nehir deltası',
                'Geniş bir nehrin iki yakasına kurulmuş yerleşim. Kıyıdaki alçak yollar taşkında ilk etkilenen '
                'yollardır; iki köprü ve bir feribot iskelesi yolu yakaları bağlar.')
    b.river = [(-0.5, 7.5), (2.5, 6.2), (5.0, 4.6), (7.5, 3.6), (10.5, 2.4)]
    b.center('H1', 'Kuzey yaka deposu', 1.0, 9.5)
    b.center('H2', 'Güney yaka deposu', 9.5, 0.5)
    b.area('A1', 'Liman mahallesi', 3.6, 7.2, 5, 340, 40)
    b.area('A2', 'Kıyı köyü', 6.2, 5.8, 4, 160, 18)
    b.area('A3', 'Çeltik tarlaları', 2.4, 3.4, 3, 90, 6)
    b.area('A4', 'Balıkçı barınağı', 8.2, 2.0, 5, 200, 35)
    b.area('A5', 'Yeni yerleşim', 5.8, 1.4, 4, 410, 22)
    for id_, name, x, y in (('K1', 'Kuzey sahil yolu', 2.0, 7.6), ('K2', 'Kuzey köprübaşı', 4.4, 5.8),
                            ('K3', 'Güney köprübaşı', 5.0, 3.8), ('K4', 'Doğu köprüsü kuzey', 8.0, 4.4),
                            ('K5', 'Doğu köprüsü güney', 7.6, 2.8), ('K6', 'Tepe yolu', 5.2, 8.6),
                            ('K7', 'Güney sahil yolu', 3.6, 4.2), ('K8', 'Feribot iskelesi kuzey', 1.0, 6.6),
                            ('K9', 'Feribot iskelesi güney', 0.8, 5.4), ('K10', 'Sanayi yolu', 7.8, 6.8)):
        b.junction(id_, name, x, y)
    b.road('H1', 'K1', 'main'); b.road('K1', 'A1', 'secondary'); b.road('A1', 'K2', 'secondary')
    b.road('K2', 'K3', 'bridge'); b.road('K3', 'A5', 'main'); b.road('A5', 'H2', 'main')
    b.road('H1', 'K6', 'main', via=((3.0, 9.4),)); b.road('K6', 'K10', 'main', via=((6.8, 8.2),))
    b.road('K10', 'K4', 'secondary'); b.road('K4', 'K5', 'bridge'); b.road('K5', 'A4', 'local'); b.road('A4', 'H2', 'secondary')
    b.road('K2', 'A2', 'local'); b.road('A2', 'K4', 'local'); b.road('K6', 'A1', 'local', via=((4.6, 7.8),))
    b.road('K3', 'K7', 'local'); b.road('K7', 'A3', 'local'); b.road('K5', 'A5', 'secondary')
    b.road('K1', 'K8', 'local'); b.road('K8', 'K9', 'bridge'); b.road('K9', 'A3', 'local', via=((1.4, 4.2),))
    b.road('A2', 'K10', 'local')
    b.dump(ROOT / 'data/nehir_deltasi.json')
    fleet(ROOT / 'data/nehir_deltasi_filo.json',
          [('V1', 'H1', 150, True, 'logistics'), ('V2', 'H1', 90, True, 'logistics'), ('V3', 'H2', 120, True, 'logistics'),
           ('V4', 'H2', 100, True, 'logistics'), ('S1', 'H1', 1, True, 'medical'), ('S2', 'H2', 1, True, 'medical'),
           ('K1', 'H2', 1, True, 'rescue')],
          [('A1-L', 'A1', 'logistics', 130, 5), ('A4-L', 'A4', 'logistics', 90, 5), ('A5-L', 'A5', 'logistics', 110, 4),
           ('A2-L', 'A2', 'logistics', 70, 4), ('A3-L', 'A3', 'logistics', 50, 3), ('A1-S', 'A1', 'medical', 1, 5),
           ('A4-S', 'A4', 'medical', 1, 5), ('A4-K', 'A4', 'rescue', 1, 5)])


def main():
    for build in (egitim, sehir, dag, delta):
        build()
    print('Haritalar üretildi: egitim_kasaba, sehir_izgara, dag_koyleri, nehir_deltasi (+ filoları)')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
