"""Auswertung eines Laufs des Code-Analysis-Tools am OWASP Benchmark for Java (Bereich Sicherheit).

Aufruf (nur Standardbibliothek):
  python3 owasp_benchmark.py <Ordner des Laufs> <expectedresults-1.2.csv> <Zielordner>

Zählweise wie OWASP (https://owasp.org/www-project-benchmark/?tab=scoring): je Testfall genau eine beabsichtigte
CWE, echt oder harmlos. Ein Testfall gilt als gemeldet, wenn ein Befund in seiner Datei auf die erwartete CWE
abgebildet wird. TP/FN bei echten, FP/TN bei harmlosen Testfällen; TPR = TP/(TP+FN), FPR = FP/(FP+TN),
Score = TPR - FPR.

Abbildung Befund -> Benchmark-CWE wie in OWASP BenchmarkUtils (Commit 4bb6db7698e4376fa028781eaf81285a81613455):
- OpenGrep (ein Fork von Semgrep): die CWE der Regel, übersetzt wie SemgrepReader.translate().
- SonarQube: über die Regel, wie SonarQubeReader.cweLookup(); nur die Regeln, die dort einer Kategorie des
  Benchmarks zugeordnet sind. Andere Regeln zählen nicht (bei OWASP "DONTCARE" oder ohne Benchmark-Kategorie).

Stufen:
- A, SAST: alle Befunde aus Schritt 3 (step3-static-analysis/findings.json), also was OpenGrep und SonarQube melden.
- B, Bereich Sicherheit: nur die Befunde, die das Tool in den Bereich Sicherheit gibt (items.json mit Duplikaten).
- C, nach dem LLM: nur Befunde mit dem Label REAL; ein Duplikat zählt mit dem Label des behaltenen Befunds.

Schreibt in den Zielordner: ergebnis.json (alle Kennzahlen), testfaelle.csv (je Testfall die Stufen),
befunde.csv (je passendem Befund: Werkzeug, Regel, Label, confidence, echt/harmlos).
"""

from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

BENCHMARKUTILS_COMMIT = "4bb6db7698e4376fa028781eaf81285a81613455"
# SemgrepReader.translate(): CWE der Regel -> CWE des Benchmarks (nur die für den Benchmark relevanten Fälle;
# alle anderen gibt translate() unverändert zurück).
SEMGREP_TRANSLATE = {22: 22, 23: 22, 35: 22, 78: 78, 79: 79, 80: 79, 89: 89, 90: 90, 326: 327, 327: 327,
                     329: 327, 696: 327, 328: 328, 330: 330, 338: 330, 501: 501, 614: 614, 643: 643, 1004: 1004}
# SonarQubeReader.cweLookup(): Regel -> CWE des Benchmarks (die Regeln mit einer Kategorie des Benchmarks).
SONAR_RULES = {"S2077": 89, "S3649": 89, "S2076": 78, "S2083": 22, "S2091": 643, "S2092": 614, "S2245": 330,
               "S5542": 327, "S5547": 327, "S4790": 328, "S2070": 328, "S5131": 79, "S3330": 1004}
TEST_FILE = re.compile(r"testcode/(BenchmarkTest\d{5})\.java$")
STAGES = ("A", "B", "C")


def main(run_dir: Path, expected_csv: Path, target: Path) -> None:
    expected = read_expected(expected_csv)
    findings = json.loads((run_dir / "step3-static-analysis" / "findings.json").read_text(encoding="utf-8"))
    security = run_dir / "step6-llm-evaluation" / "security"
    items = json.loads((security / "items.json").read_text(encoding="utf-8"))
    decisions = {d["id"]: d for d in json.loads((security / "decisions.json").read_text(encoding="utf-8"))}
    info = json.loads((security / "decisions_info.json").read_text(encoding="utf-8"))
    in_security = {item["id"] for item in items["items"]} | set(items["duplicates"])

    reported = {stage: defaultdict(bool) for stage in STAGES}
    by_tool = {tool: defaultdict(bool) for tool in ("opengrep", "sonarqube")}
    rows = []  # passende Befunde: auf die erwartete CWE ihres Testfalls abgebildet
    for index, finding in enumerate(findings):
        match = TEST_FILE.search(finding.get("file") or "")
        if not match or match.group(1) not in expected:
            continue
        test = match.group(1)
        category, real, cwe = expected[test]
        if cwe not in benchmark_cwes(finding):
            continue
        finding_id = f"S-{index + 1:04d}"
        decision = decisions.get(finding_id, {})
        canonical = decision.get("duplicate_of") or finding_id
        label = decisions.get(canonical, {}).get("label") if finding_id in in_security else None
        reported["A"][test] = True
        by_tool[finding["tool"]][test] = True
        if finding_id in in_security:
            reported["B"][test] = True
            if label == "REAL":
                reported["C"][test] = True
        if finding_id in in_security and decision.get("label") != "DUPLICATE":
            rows.append({"test": test, "category": category, "real": real, "id": finding_id, "tool": finding["tool"],
                         "rule": finding.get("rule"), "label": label,
                         "confidence": decisions.get(finding_id, {}).get("confidence"),
                         "low_confidence": bool(decisions.get(finding_id, {}).get("review"))})

    result = {
        "run": str(run_dir), "benchmarkutils_commit": BENCHMARKUTILS_COMMIT,
        "decision_model": info.get("model"), "decision_settings": info.get("settings"),
        "decision_stats": info.get("stats"),
        "stages": {stage: scores(expected, reported[stage]) for stage in STAGES},
        "sast_by_tool": {tool: scores(expected, by_tool[tool]) for tool in by_tool},
        "llm_filter": llm_filter(expected, reported["B"], reported["C"]),
        "findings": finding_stats(rows),
    }
    target.mkdir(parents=True, exist_ok=True)
    (target / "ergebnis.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with (target / "testfaelle.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["test", "category", "real", "cwe", "A_sast", "A_opengrep", "A_sonarqube", "B_security",
                         "C_llm"])
        for test, (category, real, cwe) in sorted(expected.items()):
            writer.writerow([test, category, real, cwe, reported["A"][test], by_tool["opengrep"][test],
                             by_tool["sonarqube"][test], reported["B"][test], reported["C"][test]])
    with (target / "befunde.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]) if rows else ["test"])
        writer.writeheader()
        writer.writerows(rows)
    print_tables(result)


def read_expected(path: Path) -> dict[str, tuple[str, bool, int]]:
    rows = [row for row in csv.reader(path.open(encoding="utf-8")) if row and not row[0].startswith("#")]
    return {row[0]: (row[1], row[2].strip() == "true", int(row[3])) for row in rows}


def benchmark_cwes(finding: dict) -> set[int]:
    if finding.get("tool") == "sonarqube":
        rule = str(finding.get("rule") or "").split(":")[-1]
        return {SONAR_RULES[rule]} if rule in SONAR_RULES else set()
    numbers = {int(number) for text in finding.get("cwe") or [] for number in re.findall(r"CWE-(\d+)", text)}
    return {SEMGREP_TRANSLATE.get(number, number) for number in numbers}


def scores(expected: dict, reported: dict) -> dict:
    per_category: dict[str, Counter] = defaultdict(Counter)
    for test, (category, real, _) in expected.items():
        hit = reported[test]
        per_category[category]["TP" if real and hit else "FN" if real else "FP" if hit else "TN"] += 1
    result = {category: rates(counts) for category, counts in sorted(per_category.items())}
    total = sum(per_category.values(), Counter())
    result["_gesamt"] = rates(total)
    categories = [result[category] for category in per_category]
    result["_mittel_kategorien"] = {key: round(sum(c[key] for c in categories) / len(categories), 4)
                                    for key in ("TPR", "FPR", "Score")}
    return result


def rates(counts: Counter) -> dict:
    tp, fn, fp, tn = (counts[key] for key in ("TP", "FN", "FP", "TN"))
    tpr = tp / (tp + fn) if tp + fn else 0.0
    fpr = fp / (fp + tn) if fp + tn else 0.0
    return {"TP": tp, "FN": fn, "FP": fp, "TN": tn, "TPR": round(tpr, 4), "FPR": round(fpr, 4),
            "Score": round(tpr - fpr, 4),
            "Fehlalarmanteil": round(fp / (tp + fp), 4) if tp + fp else 0.0}  # FP/(TP+FP), Exposé-KPI


def llm_filter(expected: dict, before: dict, after: dict) -> dict:
    """Was das LLM mit den Testfällen macht, die vor ihm gemeldet waren."""
    counts: Counter = Counter()
    per_category: dict[str, Counter] = defaultdict(Counter)
    for test, (category, real, _) in expected.items():
        if not before[test]:
            continue
        key = ("echt_behalten" if after[test] else "echt_verworfen") if real else \
              ("harmlos_behalten" if after[test] else "harmlos_verworfen")
        counts[key] += 1
        per_category[category][key] += 1
    return {"_gesamt": dict(counts), **{category: dict(c) for category, c in sorted(per_category.items())}}


def finding_stats(rows: list[dict]) -> dict:
    labels = Counter((("echt" if row["real"] else "harmlos"), row["label"]) for row in rows)
    confidence = Counter((("richtig" if (row["label"] == "REAL") == row["real"] else "falsch"),
                          ("niedrig" if row["low_confidence"] else "hoch")) for row in rows)
    return {"anzahl": len(rows), "labels": {f"{k[0]}/{k[1]}": n for k, n in sorted(labels.items())},
            "confidence": {f"{k[0]}/{k[1]}": n for k, n in sorted(confidence.items())},
            "werkzeuge": dict(Counter(row["tool"] for row in rows))}


def print_tables(result: dict) -> None:
    print("Stufe | TP | FN | FP | TN | TPR | FPR | Score | Fehlalarmanteil")
    for stage, name in (("A", "SAST"), ("B", "Bereich Sicherheit"), ("C", "nach LLM")):
        g = result["stages"][stage]["_gesamt"]
        print(f"{name} | {g['TP']} | {g['FN']} | {g['FP']} | {g['TN']} | {g['TPR']:.3f} | {g['FPR']:.3f} | "
              f"{g['Score']:.3f} | {g['Fehlalarmanteil']:.3f}")
    for tool in ("opengrep", "sonarqube"):
        g = result["sast_by_tool"][tool]["_gesamt"]
        print(f"SAST nur {tool} | {g['TP']} | {g['FN']} | {g['FP']} | {g['TN']} | {g['TPR']:.3f} | {g['FPR']:.3f} | "
              f"{g['Score']:.3f} | {g['Fehlalarmanteil']:.3f}")
    print("\nKategorie | A: TPR FPR Score | C: TPR FPR Score")
    for category in sorted(k for k in result["stages"]["A"] if not k.startswith("_")):
        a, c = result["stages"]["A"][category], result["stages"]["C"][category]
        print(f"{category} | {a['TPR']:.3f} {a['FPR']:.3f} {a['Score']:.3f} | {c['TPR']:.3f} {c['FPR']:.3f} "
              f"{c['Score']:.3f}")
    print("\nMittel über Kategorien:", {s: result["stages"][s]["_mittel_kategorien"] for s in STAGES})
    print("LLM-Filter:", result["llm_filter"]["_gesamt"])
    print("Befunde:", result["findings"])


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*(Path(argument).expanduser() for argument in sys.argv[1:]))
