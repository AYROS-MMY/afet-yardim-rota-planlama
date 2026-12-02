"""Macar yöntemi (Kuhn, 1955): iki parçalı ağırlıklı eşleştirmenin kesin çözümü.

Bağımlılığı yoktur; atama modülü ve değerlendirme betikleri birlikte kullanır.
"""

from .model import ValidationError


def hungarian_max(weights: list[list[float | None]]) -> list[int | None]:
    """Satırları sütunlara toplam ağırlığı en büyük olacak şekilde eşleştir.

    weights[i][j] None ise i ve j eşleşemez. Dikdörtgen matrisler desteklenir;
    her satır en fazla bir sütuna, her sütun en fazla bir satıra atanır ve
    eşleşmemek serbesttir (ağırlığı 0). Ağırlıklar pozitif olmalıdır.
    Döner: her satır için sütun indeksi veya None. Karmaşıklık O(n³).
    """
    rows = len(weights)
    cols = len(weights[0]) if rows else 0
    if any(len(r) != cols for r in weights):
        raise ValidationError('Ağırlık matrisi dikdörtgen olmalıdır.')
    for row in weights:
        for w in row:
            if w is not None and not w > 0:
                raise ValidationError('Eşleşme ağırlıkları pozitif olmalıdır.')
    n = max(rows, cols)
    if n == 0:
        return []
    # Kare maliyet matrisi: maliyet = -ağırlık; yasak veya sahte hücre = 0 (eşleşmemek).
    cost = [[0.0] * (n + 1) for _ in range(n + 1)]
    for i in range(rows):
        for j in range(cols):
            if weights[i][j] is not None:
                cost[i + 1][j + 1] = -weights[i][j]
    inf = float('inf')
    u, v = [0.0] * (n + 1), [0.0] * (n + 1)
    p, way = [0] * (n + 1), [0] * (n + 1)
    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [inf] * (n + 1)
        used = [False] * (n + 1)
        while True:
            used[j0] = True
            i0, delta, j1 = p[j0], inf, 0
            for j in range(1, n + 1):
                if not used[j]:
                    cur = cost[i0][j] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j], way[j] = cur, j0
                    if minv[j] < delta:
                        delta, j1 = minv[j], j
            for j in range(n + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break
    result: list[int | None] = [None] * rows
    for j in range(1, n + 1):
        i = p[j] - 1
        if 0 <= i < rows and j - 1 < cols and weights[i][j - 1] is not None:
            result[i] = j - 1
    return result
