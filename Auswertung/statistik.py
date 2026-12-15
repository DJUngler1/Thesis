"""Statistische Hilfsfunktionen für die Auswertung am OWASP Benchmark (nur Standardbibliothek).

- t_test_einseitig: einseitiger t-Test auf einen Mittelwert, H0: Mittelwert <= 0 (bei Differenzen je Befund
  also der gepaarte t-Test).
- clopper_pearson: exaktes Konfidenzintervall für einen Anteil, zweiseitig und als einseitige Obergrenze.
- mcnemar_exakt: exakter McNemar-Test (zweiseitig) aus den beiden Zahlen ungleich entschiedener Paare.
- holm: p-Werte nach Holm für mehrere Tests korrigiert.
- bootstrap_untergrenze: einseitige untere Grenze (Perzentil) einer Kennzahl, die aus Summen berechnet wird.

Die Verteilungsfunktionen der t- und der Beta-Verteilung laufen über die regularisierte unvollständige
Betafunktion (Kettenbruch nach Lentz).
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence


def betainc(a: float, b: float, x: float) -> float:
    """Regularisierte unvollständige Betafunktion I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x))
    if x < (a + 1.0) / (a + b + 2.0):
        return front * _betacf(a, b, x) / a
    return 1.0 - front * _betacf(b, a, 1.0 - x) / b


def _betacf(a: float, b: float, x: float) -> float:
    tiny, eps = 1e-300, 1e-15
    c, d = 1.0, 1.0 - (a + b) * x / (a + 1.0)
    d = 1.0 / (d if abs(d) > tiny else tiny)
    result = d
    for m in range(1, 10000):
        for numerator in (m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m)),
                          -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))):
            d = 1.0 + numerator * d
            d = 1.0 / (d if abs(d) > tiny else tiny)
            c = 1.0 + numerator / c
            c = c if abs(c) > tiny else tiny
            result *= c * d
        if abs(c * d - 1.0) < eps:
            break
    return result


def beta_quantil(q: float, a: float, b: float) -> float:
    """Quantil der Beta-Verteilung (Bisektion)."""
    low, high = 0.0, 1.0
    for _ in range(200):
        middle = (low + high) / 2
        if betainc(a, b, middle) < q:
            low = middle
        else:
            high = middle
    return (low + high) / 2


def t_oben(t: float, df: float) -> float:
    """P(T > t) für die t-Verteilung mit df Freiheitsgraden."""
    tail = 0.5 * betainc(df / 2.0, 0.5, df / (df + t * t))
    return tail if t >= 0 else 1.0 - tail


def t_test_einseitig(werte: Sequence[float]) -> dict:
    """Einseitiger t-Test, H0: Mittelwert <= 0, H1: Mittelwert > 0."""
    n = len(werte)
    mittel = sum(werte) / n
    sd = math.sqrt(sum((w - mittel) ** 2 for w in werte) / (n - 1))
    t = mittel / (sd / math.sqrt(n)) if sd > 0 else math.inf if mittel > 0 else -math.inf
    return {"n": n, "mittelwert": mittel, "standardabweichung": sd, "t": t, "df": n - 1,
            "p_einseitig": t_oben(t, n - 1) if math.isfinite(t) else (0.0 if t > 0 else 1.0)}


def clopper_pearson(k: int, n: int, niveau: float = 0.95) -> dict:
    """Exaktes Intervall für k von n: zweiseitig (je (1 - niveau) / 2 außen) und die einseitige Obergrenze."""
    alpha = 1.0 - niveau
    unten = 0.0 if k == 0 else beta_quantil(alpha / 2, k, n - k + 1)
    oben = 1.0 if k == n else beta_quantil(1 - alpha / 2, k + 1, n - k)
    oben_einseitig = 1.0 if k == n else beta_quantil(1 - alpha, k + 1, n - k)
    return {"k": k, "n": n, "anteil": k / n if n else None, "unten": unten, "oben": oben,
            "oben_einseitig": oben_einseitig, "niveau": niveau}


def mcnemar_exakt(b: int, c: int) -> float:
    """Exakter McNemar-Test, zweiseitig: b und c sind die Paare, die nur einer der beiden Läufe richtig hat."""
    n = b + c
    if n == 0:
        return 1.0
    kleiner = min(b, c)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(kleiner + 1)) / 2 ** n)


def holm(p_werte: Sequence[float]) -> list[float]:
    """Nach Holm korrigierte p-Werte, in der Reihenfolge der Eingabe."""
    m = len(p_werte)
    reihenfolge = sorted(range(m), key=lambda i: p_werte[i])
    korrigiert = [0.0] * m
    bisher = 0.0
    for rang, index in enumerate(reihenfolge):
        bisher = max(bisher, min(1.0, (m - rang) * p_werte[index]))
        korrigiert[index] = bisher
    return korrigiert


def bootstrap_untergrenze(gruppen: Sequence[Sequence[float]], kennzahl: Callable[[list[float]], float],
                          ziehungen: int, niveau: float = 0.95, seed: int = 1) -> dict:
    """Einseitige untere Perzentilgrenze einer Kennzahl aus Summen.

    gruppen: je Ziehungseinheit (Befund oder Datei) ein Vektor von Summanden; kennzahl bekommt die Summe der
    gezogenen Vektoren."""
    rng = random.Random(seed)
    n = len(gruppen)
    breite = len(gruppen[0])
    werte = []
    for _ in range(ziehungen):
        summe = [0.0] * breite
        for index in rng.choices(range(n), k=n):
            for j, wert in enumerate(gruppen[index]):
                summe[j] += wert
        werte.append(kennzahl(summe))
    werte.sort()
    return {"untergrenze": werte[int((1 - niveau) * ziehungen)], "median": werte[ziehungen // 2],
            "ziehungen": ziehungen, "einheiten": n, "niveau": niveau, "seed": seed}
