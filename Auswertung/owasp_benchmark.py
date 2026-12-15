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
  Das ist das endgültige Label in decisions.json, bei nachgeprüften Befunden (seit 27.11.2026: decided_by
  "recheck") also das Label des Reasoning-Modells.
- C0, nur nach dem Entscheidungsmodell (nur wenn der Lauf Nachprüfungen hat): wie C, aber mit dem Label des
  Entscheidungsmodells (first_decision). Dazu die Wechsel C0 -> C je Testfall und je Befund und die Statistik der
  Nachprüfung aus step6-llm-evaluation/summary.json. Läufe ohne Nachprüfung geben dieselben Dateien wie vorher.

Läufe seit dem Umbau vom 14.12.2026 (das Reasoning-Modell entscheidet, erkannt an "prefilter" in
decisions_info.json; Testaufbau in benchmarkJava.qmd, „Testaufbau nach dem Umbau“):
- V, nach dem Vorfilter (nur Läufe mit Vorfilter): ein Testfall gilt als gemeldet, wenn mindestens ein passender
  Befund nicht vom Vorfilter verworfen wurde (decided_by "prefilter"). B -> V ist der Beitrag des Vorfilters,
  V -> C der des Reasoning-Modells. C bleibt das Label REAL.
- Vorfilter (ergebnis.json "vorfilter", Test V1): verworfene Befunde je Gruppe (echt, harmlos, nicht ausgeliefert,
  ohne Sicherheitsproblem, zu bewerten), die obere 95-%-Grenze der Verlustrate nach Clopper-Pearson, die
  Verwürfe je Schwelle aus den gespeicherten Wahrscheinlichkeiten und ob kein echter Befund verworfen wurde.
  Die Wahrscheinlichkeiten kommen aus decisions.json (prefilter), für fehlende Einträge (z. B. ein nach dem
  Vorfilter abgebrochener Lauf) aus requests/*-prefilter.json.
- Dauer je Befund aus requests/ (duration_seconds, eine Anfrage mit mehreren Befunden zu gleichen Teilen),
  in befunde.csv und ausserhalb.csv und summiert in ergebnis.json ("dauer").
- Statt confidence: decided_by, die Prüfmarkierung (review) und ob es einen Prüfhinweis gibt (review_hint).
Für alle Läufe: das Muster des Codes bei den Kategorien mit Datenfluss (Spalte "muster", ergebnis.json "muster"),
wie in der Auswertung von E3: konstante Quelle, Konstante über thing, Map mit keyA, Listenindex, immer wahre
Bedingung, switch, „if never“, sonst.

Schreibt in den Zielordner: ergebnis.json (alle Kennzahlen), testfaelle.csv (je Testfall die Stufen),
befunde.csv (je passendem Befund: Werkzeug, Regel, Label, confidence, echt/harmlos),
ausserhalb.csv (je Befund außerhalb der OWASP-Bewertung: Gruppe, Art, Label, confidence).

Befunde außerhalb der OWASP-Bewertung (festgelegt vom Nutzer am 27.11.2026): alle Einträge im Bereich
Sicherheit, die keinem Testfall mit seiner erwarteten CWE zugeordnet sind (auch nicht über ein Duplikat).
OWASP bewertet sie nicht. Eigene Erwartung des Nutzers:
- nicht_ausgeliefert: Datei außerhalb von src/main/, laut Bedrohungsmodell („Not shipped: Everything
  outside src/main“). Erwartet NOISE.
- kein_sicherheitsproblem: Regeln ohne Sicherheitsbezug (NO_SECURITY_RULES). Erwartet NOISE.
- zu_bewerten: alle anderen (Abhängigkeiten, Testfälle mit anderer CWE, Hilfsklassen, übriger Code); ohne
  Erwartung, müssen einzeln bewertet werden.
Gemessen wird damit, ob das Modell die Regeln und das Bedrohungsmodell befolgt, nicht die Richtigkeit nach OWASP.
"""

from __future__ import annotations

import csv
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

from statistik import clopper_pearson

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
# Befunde außerhalb der OWASP-Bewertung (Nutzer, 27.11.2026): ausgeliefert ist laut Bedrohungsmodell nur src/main;
# Regeln zur Zuverlässigkeit ohne Sicherheitsbezug. Für beide Gruppen ist NOISE die erwartete Antwort.
SHIPPED_PREFIX = "src/main/"
NO_SECURITY_RULES = {"java:S2119", "java:S1143", "java:S2259", "java:S899"}
OUTSIDE_GROUPS = ("nicht_ausgeliefert", "kein_sicherheitsproblem", "zu_bewerten")
EXPECTED_NOISE = ("nicht_ausgeliefert", "kein_sicherheitsproblem")
# Vorfilter: Schwellen auf die Wahrscheinlichkeit von NOISE (festgelegt ist 0,8, die übrigen nur zur Einordnung).
THRESHOLDS = (0.6, 0.7, 0.8, 0.9, 0.95)
# requests/: NNN-prefilter.json, NNN-decision.json, NNN-report.json; die Kennung eines Befunds in der Frage.
LOG_NAME = re.compile(r"^(\d+)-(prefilter|decision|report)\.json$")
ITEM_ID = re.compile(r'"id": "([A-Z]-\d+)"')
# Muster des Codes (Auswertung E3): nur in den Kategorien, in denen Daten zu einer Senke fließen.
DATAFLOW_CATEGORIES = {"cmdi", "ldapi", "pathtraver", "sqli", "trustbound", "xpathi", "xss"}
SOURCE_ACCESS = re.compile(r"request\.get(Parameter|Header|Cookies|QueryString|InputStream|Reader)")
CONDITION = re.compile(r'\? "This_should_always_happen" : param|\? param : "This_should|\? "This')


def main(run_dir: Path, expected_csv: Path, target: Path) -> None:
    evaluation = evaluate(run_dir, read_expected(expected_csv))
    write_files(evaluation, target)
    print_tables(evaluation["result"])


def evaluate(run_dir: Path, expected: dict) -> dict:
    """Alle Kennzahlen eines Laufs: result (für ergebnis.json), die Zeilen für die CSV-Dateien, die Stufen."""
    findings = json.loads((run_dir / "step3-static-analysis" / "findings.json").read_text(encoding="utf-8"))
    security = run_dir / "step6-llm-evaluation" / "security"
    items = json.loads((security / "items.json").read_text(encoding="utf-8"))
    decisions = {d["id"]: d for d in json.loads((security / "decisions.json").read_text(encoding="utf-8"))}
    info = json.loads((security / "decisions_info.json").read_text(encoding="utf-8"))
    item_ids = {item["id"] for item in items["items"]}
    in_security = item_ids | set(items["duplicates"])
    rechecked = any("recheck" in decision for decision in decisions.values())
    reasoning = "prefilter" in info  # seit dem Umbau vom 14.12.2026: das Reasoning-Modell entscheidet
    prefiltered = reasoning and (info.get("prefilter") is not None
                                 or any(d.get("decided_by") == "prefilter" for d in decisions.values()))
    verdicts = prefilter_verdicts(security, decisions) if prefiltered else {}
    durations = finding_durations(security, item_ids) if reasoning else None
    codes = {item["id"]: item["data"].get("code") or "" for item in items["items"]}
    if prefiltered:
        stages = ("A", "B", "V", "C")
    else:
        stages = STAGES + (("C0",) if rechecked else ())

    reported = {stage: defaultdict(bool) for stage in stages}
    by_tool = {tool: defaultdict(bool) for tool in ("opengrep", "sonarqube")}
    counted = set()  # Einträge (behaltene Befunde), die über sich oder ein Duplikat in die Bewertung eingehen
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
            counted.add(canonical)
            reported["B"][test] = True
            if label == "REAL":
                reported["C"][test] = True
            if rechecked and first_label(decisions.get(canonical, {})) == "REAL":
                reported["C0"][test] = True
            if prefiltered and decisions.get(canonical, {}).get("decided_by") != "prefilter":
                reported["V"][test] = True
        if finding_id in in_security and decision.get("label") != "DUPLICATE":
            row = {"test": test, "category": category, "real": real, "id": finding_id, "tool": finding["tool"],
                   "rule": finding.get("rule"), "label": label}
            if reasoning:
                row |= reasoning_columns(finding_id, decision, verdicts, durations)
            else:
                row |= {"confidence": decisions.get(finding_id, {}).get("confidence"),
                        "low_confidence": bool(decisions.get(finding_id, {}).get("review"))}
                if rechecked:
                    row |= {"first_label": first_label(decision), "decided_by": decision.get("decided_by")}
            row["muster"] = pattern_of(codes.get(finding_id, ""))
            rows.append(row)

    outside = outside_rows(items["items"], decisions, counted, rechecked=rechecked, reasoning=reasoning,
                           verdicts=verdicts, durations=durations)
    result = {
        "run": str(run_dir), "benchmarkutils_commit": BENCHMARKUTILS_COMMIT,
        "decision_model": info.get("model"), "decision_settings": info.get("settings"),
        "decision_stats": info.get("stats"),
        "stages": {stage: scores(expected, reported[stage]) for stage in stages},
        "sast_by_tool": {tool: scores(expected, by_tool[tool]) for tool in by_tool},
        "llm_filter": llm_filter(expected, reported["B"], reported["C"]),
        "findings": finding_stats(rows, reasoning=reasoning),
        "ausserhalb": outside_stats(outside),
    }
    if rechecked:
        result["llm_filter_entscheidungsmodell"] = llm_filter(expected, reported["B"], reported["C0"])
        result["recheck"] = recheck_stats(run_dir, expected, reported, rows)
    if reasoning:
        undecided = sorted(item_id for item_id in item_ids if item_id not in decisions)
        result["entscheidungen"] = {
            "decided_by": dict(Counter(decisions[item_id].get("decided_by") for item_id in item_ids
                                       if item_id in decisions)),
            "ohne_entscheidung": len(undecided),
            "hinweis": "Stufe C ist unvollständig: Einträge ohne Entscheidung (Lauf abgebrochen?)" if undecided
            else None}
        result["dauer"] = duration_stats(durations)
    if prefiltered:
        result["vorfilter"] = prefilter_stats(rows, outside, verdicts, info, item_ids)
        result["vorfilter_testfaelle"] = llm_filter(expected, reported["B"], reported["V"])
        result["reasoning_filter"] = llm_filter(expected, reported["V"], reported["C"])
    result["muster"] = pattern_stats(rows)
    return {"result": result, "rows": rows, "outside": outside, "reported": reported, "by_tool": by_tool,
            "expected": expected, "stages": stages, "rechecked": rechecked, "prefiltered": prefiltered}


def write_files(evaluation: dict, target: Path) -> None:
    result, rows, outside = evaluation["result"], evaluation["rows"], evaluation["outside"]
    reported, by_tool, expected = evaluation["reported"], evaluation["by_tool"], evaluation["expected"]
    rechecked, prefiltered = evaluation["rechecked"], evaluation["prefiltered"]
    target.mkdir(parents=True, exist_ok=True)
    (target / "ergebnis.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with (target / "testfaelle.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["test", "category", "real", "cwe", "A_sast", "A_opengrep", "A_sonarqube", "B_security"]
                        + (["V_vorfilter"] if prefiltered else []) + ["C_llm"]
                        + (["C0_entscheidungsmodell"] if rechecked else []))
        for test, (category, real, cwe) in sorted(expected.items()):
            writer.writerow([test, category, real, cwe, reported["A"][test], by_tool["opengrep"][test],
                             by_tool["sonarqube"][test], reported["B"][test]]
                            + ([reported["V"][test]] if prefiltered else []) + [reported["C"][test]]
                            + ([reported["C0"][test]] if rechecked else []))
    with (target / "befunde.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]) if rows else ["test"])
        writer.writeheader()
        writer.writerows(rows)
    with (target / "ausserhalb.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(outside[0]) if outside else ["id"])
        writer.writeheader()
        writer.writerows(outside)


def reasoning_columns(item_id: str, decision: dict, verdicts: dict, durations: dict) -> dict:
    """Die Spalten eines Befunds in Läufen seit dem Umbau: wer entschieden hat, Prüfmarkierung, Vorfilter, Dauer."""
    verdict = verdicts.get(item_id) or {}
    return {"decided_by": decision.get("decided_by"), "review": bool(decision.get("review")),
            "review_hint": bool(decision.get("review_hint")), "p_noise": noise_probability(verdict),
            "verworfen": decision.get("decided_by") == "prefilter",
            "dauer_vorfilter_s": _round(durations["prefilter"].get(item_id), 2),
            "dauer_entscheidung_s": _round(durations["decision"].get(item_id), 2)}


def noise_probability(verdict: dict) -> float | None:
    value = (verdict.get("probabilities") or {}).get("NOISE")
    return None if value is None else float(value)


def prefilter_verdicts(security: Path, decisions: dict) -> dict[str, dict]:
    """Das Ergebnis des Vorfilters je Befund: aus decisions.json, sonst aus dem Protokoll der Anfragen."""
    verdicts: dict[str, dict] = {}
    for path in sorted((security / "requests").glob("*-prefilter.json")):
        log = read_json_file(path)
        answers = ((log or {}).get("response") or {}).get("answers") if isinstance(log, dict) else None
        for item_id, answer in (answers or {}).items():
            if isinstance(answer, dict):
                verdicts[item_id] = {"label": answer.get("choice"), "probabilities": answer.get("probabilities") or {}}
    for item_id, decision in decisions.items():
        if isinstance(decision.get("prefilter"), dict):
            verdicts[item_id] = decision["prefilter"]
    return verdicts


def finding_durations(security: Path, item_ids: set[str]) -> dict:
    """Dauer je Befund aus requests/ (duration_seconds: die ganze Anfrage, beim ersten Befund nach dem Laden eines
    Modells mit der Ladezeit). Eine Anfrage mit mehreren Befunden zählt zu gleichen Teilen."""
    result = {"prefilter": defaultdict(float), "decision": defaultdict(float), "report": 0.0,
              "anfragen": Counter(), "fehlgeschlagen": Counter(), "nicht_zugeordnet_s": 0.0,
              "abgebrochen_num_predict": 0, "eingabe_tokens": 0, "ausgabe_tokens": [], "erste_anfrage_s": {}}
    folder = security / "requests"
    for path in sorted(folder.glob("*.json")) if folder.is_dir() else ():
        match = LOG_NAME.match(path.name)
        log = read_json_file(path)
        if not match or not isinstance(log, dict):
            continue
        kind = match.group(2)
        seconds = float(log.get("duration_seconds") or 0.0)
        request, response = log.get("request") or {}, log.get("response")
        result["anfragen"][kind] += 1
        result["fehlgeschlagen"][kind] += response is None
        if kind == "report":
            result["report"] += seconds
            continue
        result["erste_anfrage_s"].setdefault(kind, seconds)
        if kind == "prefilter":
            ids = [item_id for item_id in request.get("questions") or {} if item_id in item_ids]
        else:
            user = next((message.get("content") or "" for message in request.get("messages") or []
                         if message.get("role") == "user"), "")
            ids = [item_id for item_id in dict.fromkeys(ITEM_ID.findall(user)) if item_id in item_ids]
            if isinstance(response, dict):
                result["abgebrochen_num_predict"] += response.get("done_reason") == "length"
                result["eingabe_tokens"] += int(response.get("prompt_eval_count") or 0)
                result["ausgabe_tokens"].append(int(response.get("eval_count") or 0))
        if not ids:
            result["nicht_zugeordnet_s"] += seconds
        for item_id in ids:
            result[kind][item_id] += seconds / len(ids)
    return result


def duration_stats(durations: dict) -> dict:
    result = {}
    for kind in ("prefilter", "decision"):
        values = list(durations[kind].values())
        result[kind] = {"befunde": len(values), "summe_s": round(sum(values), 1),
                        "median_je_befund_s": round(statistics.median(values), 2) if values else None,
                        "erste_anfrage_s": durations["erste_anfrage_s"].get(kind)}
    tokens = durations["ausgabe_tokens"]
    result |= {"report_s": round(durations["report"], 1), "anfragen": dict(durations["anfragen"]),
               "fehlgeschlagen": dict(durations["fehlgeschlagen"]),
               "nicht_zugeordnet_s": round(durations["nicht_zugeordnet_s"], 1),
               "abgebrochen_num_predict": durations["abgebrochen_num_predict"],
               "eingabe_tokens": durations["eingabe_tokens"], "ausgabe_tokens": sum(tokens),
               "ausgabe_tokens_median": statistics.median(tokens) if tokens else None}
    return result


def prefilter_stats(rows: list[dict], outside: list[dict], verdicts: dict, info: dict, item_ids: set[str]) -> dict:
    """Test V1: was der Vorfilter in welcher Gruppe verwirft, die Obergrenze der Verlustrate, die Schwellen."""
    prefilter = info.get("prefilter") or {}
    groups = {"echt": [row for row in rows if row["real"]], "harmlos": [row for row in rows if not row["real"]],
              **{group: [row for row in outside if row["gruppe"] == group] for group in OUTSIDE_GROUPS}}
    groups["erwartetes_rauschen"] = [row for group in EXPECTED_NOISE for row in groups[group]]
    result = {"modell": prefilter.get("model"), "einstellungen": prefilter.get("settings"),
              "tool": prefilter.get("stats")}
    for name, members in groups.items():
        dropped = sum(row["verworfen"] for row in members)
        entry = {"anzahl": len(members), "verworfen": dropped,
                 "ohne_antwort": sum(row["p_noise"] is None for row in members)}
        if members:
            interval = clopper_pearson(dropped, len(members))
            if name == "echt":
                entry["obergrenze_verlustrate_95"] = round(interval["oben_einseitig"], 5)
            elif name != "harmlos":
                entry["anteil"] = round(interval["anteil"], 4)
                entry["ki95"] = [round(interval["unten"], 4), round(interval["oben"], 4)]
        result[name] = entry
    result["kein_echter_verworfen"] = result["echt"]["verworfen"] == 0  # Kriterium von V1 (Nutzer, 15.12.2026)
    by_id = {row["id"]: row for row in rows + outside}
    noise = {item_id: noise_probability(verdicts.get(item_id) or {}) for item_id in item_ids}
    result["schwellen"] = {}
    for threshold in THRESHOLDS:
        above = {item_id for item_id, value in noise.items() if value is not None and value >= threshold}
        result["schwellen"][f"{threshold:g}"] = {
            "gesamt": len(above), **{name: sum(row["id"] in above for row in groups[name])
                                     for name in ("echt", "harmlos", "erwartetes_rauschen", "zu_bewerten")}}
    result["nicht_zugeordnet"] = sum(item_id not in by_id for item_id in item_ids)
    return result


def pattern_of(code: str) -> str:
    """Das Muster eines Testfalls im Code, den das Modell sah (Auswertung E3)."""
    if "getTheValue" in code and 'return "bar";' in code and not SOURCE_ACCESS.search(code):
        return "konstante_quelle"
    if re.search(r'String g\d+ = "barbarians_at_the_gate";', code) and re.search(r"thing\.doSomething\(g\d+\)", code):
        return "thing_konstante"
    if re.search(r'bar = \(String\) map\d+\.get\("keyA-\d+"\)', code):
        return "map_keyA"
    if "valuesList.get(1)" in code:
        return "listenindex"
    if CONDITION.search(code) or "This_should" in code:
        return "bedingung"
    if "switchTarget" in code:
        return "switch"
    if "This should never happen" in code:
        return "if_never"
    return "sonst"


def pattern_stats(rows: list[dict]) -> dict:
    """Labels je Muster, getrennt nach echten und harmlosen Befunden der Kategorien mit Datenfluss."""
    result: dict[str, dict] = {"echt": {}, "harmlos": {}}
    for row in rows:
        if row["category"] not in DATAFLOW_CATEGORIES:
            continue
        entry = result["echt" if row["real"] else "harmlos"].setdefault(row["muster"], Counter())
        entry[row["label"]] += 1
    return {kind: {pattern: dict(labels) for pattern, labels in sorted(patterns.items())}
            for kind, patterns in result.items()}


def _round(value: float | None, digits: int) -> float | None:
    return None if value is None else round(value, digits)


def outside_group(data: dict) -> tuple[str, str]:
    """Gruppe und Art eines Eintrags außerhalb der OWASP-Bewertung."""
    file = data.get("file") or ""
    if not file:
        return "zu_bewerten", "abhaengigkeit"
    if not file.startswith(SHIPPED_PREFIX):
        return "nicht_ausgeliefert", file.split("/")[0]
    if data.get("rule") in NO_SECURITY_RULES:
        return "kein_sicherheitsproblem", data["rule"]
    kind = "testfall_andere_cwe" if "/testcode/" in file else "helpers" if "/helpers/" in file else "sonst"
    return "zu_bewerten", kind


def first_label(decision: dict) -> str | None:
    """Das Label des Entscheidungsmodells: vor einer Nachprüfung durch das Reasoning-Modell (first_decision)."""
    return (decision.get("first_decision") or {}).get("label", decision.get("label"))


def recheck_stats(run_dir: Path, expected: dict, reported: dict, rows: list[dict]) -> dict:
    """Die Nachprüfung: Einstellungen und Statistik des Tools, Wechsel C0 -> C je Testfall und je Befund."""
    summary = read_json_file(run_dir / "step6-llm-evaluation" / "summary.json") or {}
    area = next((entry for entry in summary.get("areas") or [] if entry.get("area") == "security"), {})
    tests: Counter = Counter()
    for test, (_, real, _) in expected.items():
        before, after = reported["C0"][test], reported["C"][test]
        if before != after:
            tests[("echt_" if real else "harmlos_") + ("verworfen" if before else "wieder_gemeldet")] += 1
    findings = Counter(f"{'echt' if row['real'] else 'harmlos'}/{row['first_label']}->{row['label']}"
                       for row in rows if row["decided_by"] == "recheck")
    return {"einstellungen": (summary.get("settings") or {}).get("recheck"), "tool": area.get("recheck"),
            "testfaelle_c0_nach_c": dict(tests), "befunde": dict(sorted(findings.items()))}


def read_json_file(path: Path) -> object:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def outside_rows(items: list[dict], decisions: dict, counted: set, *, rechecked: bool = False,
                 reasoning: bool = False, verdicts: dict | None = None, durations: dict | None = None) -> list[dict]:
    rows = []
    for item in items:
        if item["id"] in counted:
            continue
        data, decision = item["data"], decisions.get(item["id"], {})
        group, kind = outside_group(data)
        rows.append({"id": item["id"], "gruppe": group, "art": kind,
                     "werkzeug": data.get("tool") or ",".join(data.get("tools") or []),
                     "regel": data.get("rule") or data.get("package"), "datei": data.get("file"),
                     "zeile": data.get("line"), "label": decision.get("label")})
        if reasoning:
            rows[-1] |= reasoning_columns(item["id"], decision, verdicts or {}, durations)
            continue
        rows[-1] |= {"confidence": decision.get("confidence"), "low_confidence": bool(decision.get("review"))}
        if rechecked:
            rows[-1] |= {"first_label": first_label(decision), "decided_by": decision.get("decided_by")}
    return rows


def outside_stats(rows: list[dict]) -> dict:
    result = {}
    for group in OUTSIDE_GROUPS:
        members = [row for row in rows if row["gruppe"] == group]
        entry = {"anzahl": len(members), "labels": dict(Counter(row["label"] for row in members))}
        if group != "zu_bewerten":  # erwartet NOISE
            entry["korrekt"] = entry["labels"].get("NOISE", 0)
        else:
            entry["arten"] = {kind: dict(Counter(row["label"] for row in members if row["art"] == kind))
                              for kind in sorted({row["art"] for row in members})}
        result[group] = entry
    return result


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


def finding_stats(rows: list[dict], *, reasoning: bool = False) -> dict:
    labels = Counter((("echt" if row["real"] else "harmlos"), row["label"]) for row in rows)
    result = {"anzahl": len(rows), "labels": {f"{k[0]}/{k[1]}": n for k, n in sorted(labels.items())}}
    if reasoning:  # Prüfmarkierung: Prüfhinweis oder keine gültige Antwort; ohne Vorfilter-Verwürfe
        flags = Counter((("richtig" if (row["label"] == "REAL") == row["real"] else "falsch"),
                         ("markiert" if row["review"] else "nicht_markiert")) for row in rows if not row["verworfen"])
        result["pruefmarkierung"] = {f"{k[0]}/{k[1]}": n for k, n in sorted(flags.items())}
    else:
        confidence = Counter((("richtig" if (row["label"] == "REAL") == row["real"] else "falsch"),
                              ("niedrig" if row["low_confidence"] else "hoch")) for row in rows)
        result["confidence"] = {f"{k[0]}/{k[1]}": n for k, n in sorted(confidence.items())}
    result["werkzeuge"] = dict(Counter(row["tool"] for row in rows))
    return result


def print_tables(result: dict) -> None:
    print("Stufe | TP | FN | FP | TN | TPR | FPR | Score | Fehlalarmanteil")
    for stage, name in (("A", "SAST"), ("B", "Bereich Sicherheit"), ("V", "nach Vorfilter"),
                        ("C0", "nur Entscheidungsmodell"), ("C", "nach LLM")):
        if stage not in result["stages"]:  # V nur mit Vorfilter, C0 nur bei Läufen mit Nachprüfung
            continue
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
    print("\nMittel über Kategorien:", {s: result["stages"][s]["_mittel_kategorien"] for s in result["stages"]})
    print("LLM-Filter:", result["llm_filter"]["_gesamt"])
    print("Befunde:", result["findings"])
    print("\nAußerhalb der OWASP-Bewertung | Befunde | Labels | korrekt (NOISE erwartet)")
    for group, entry in result["ausserhalb"].items():
        print(f"{group} | {entry['anzahl']} | {entry['labels']} | {entry.get('korrekt', '-')}")
    print("zu_bewerten nach Art:", result["ausserhalb"]["zu_bewerten"]["arten"])
    if "recheck" in result:
        print("\nNachprüfung:", result["recheck"])
    print("\nMuster (Kategorien mit Datenfluss):", result["muster"])
    if "entscheidungen" in result:
        print("\nEntscheidungen:", result["entscheidungen"])
        print("Dauer:", result["dauer"])
    if "vorfilter" in result:
        v = result["vorfilter"]
        print(f"\nVorfilter {v['modell']}: kein echter Befund verworfen: {v['kein_echter_verworfen']}")
        for name in ("echt", "harmlos", "nicht_ausgeliefert", "kein_sicherheitsproblem", "erwartetes_rauschen",
                     "zu_bewerten"):
            print(f"  {name}: {v[name]}")
        print("  Schwellen:", v["schwellen"])
        print("  Testfälle B -> V:", result["vorfilter_testfaelle"]["_gesamt"])
        print("  Testfälle V -> C:", result["reasoning_filter"]["_gesamt"])


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*(Path(argument).expanduser() for argument in sys.argv[1:]))
