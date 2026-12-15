"""Vergleich von Läufen am OWASP Benchmark (Tests ab 15.12.2026, benchmarkJava.qmd, „Testaufbau nach dem Umbau“).

Aufruf (nur Standardbibliothek):
  python3 vergleich.py zeit <Lauf ohne Vorfilter> <Lauf mit Vorfilter> <expectedresults-1.2.csv> <Zielordner>
                       [--mindestens 0.10] [--ziehungen 10000] [--seed 1] [--vorfilter-wie <Lauf aus V1>]
  python3 vergleich.py reasoning <expectedresults-1.2.csv> <Referenzlauf> <Lauf> [<Lauf> ...] [--ziel <Ordner>]

zeit, Test V2 (Kriterien des Nutzers vom 15.12.2026): Spart der Vorfilter mindestens 10 % der Zeit, ohne einen
echten Befund zu verwerfen?
- Je Befund i (Einträge im Bereich Sicherheit ohne Duplikate): o_i die Dauer der Entscheidung im Lauf ohne
  Vorfilter, p_i die Dauer des Vorfilters und m_i die der Entscheidung im Lauf mit Vorfilter (0, wenn verworfen),
  aus requests/ (duration_seconds; eine Anfrage mit mehreren Befunden zu gleichen Teilen). Die Zusammenfassung
  und nicht zugeordnete Anfragen werden gleichmäßig auf die Befunde verteilt.
- Ersparnis S = (Summe o - Summe (p + m)) / Summe o.
- Haupttest: H0 S <= mindestens gegen H1 S > mindestens, einseitig, alpha = 0,05. S > s0 genau dann, wenn die
  Summe der e_i = o_i - (p_i + m_i) - s0 * o_i positiv ist; geprüft wird das mit dem einseitigen t-Test auf den
  Mittelwert der e_i (gepaart je Befund). Dazu der Test gegen 0 (spart der Vorfilter überhaupt Zeit?).
- Kontrolle: einseitige untere 95-%-Grenze von S per Bootstrap, einmal über Befunde, einmal über Dateien (Befunde
  derselben Datei teilen Code).
- Angenommen nur, wenn der Haupttest signifikant ist und der Vorfilter keinen Befund eines echten Testfalls
  verworfen hat (owasp_benchmark.py, "vorfilter").
- Weitere Kontrollen: Drift (dieselbe Anfrage in beiden Läufen: m_i - o_i bei den behaltenen Befunden), gleiche
  Labels der behaltenen Befunde, übernommene Anfragen (--resume) in den Läufen, die Wanduhr aus summary.json,
  mit --vorfilter-wie: verwirft der Vorfilter dieselben Befunde wie im Lauf aus V1?
- Schreibt zeit.json und zeit_befunde.csv.

reasoning, R-Tests (Erfolgskriterien des Nutzers vom 15.12.2026), je Lauf gegen den Referenzlauf (E3):
1. FPR signifikant unter der Referenz: exakter McNemar-Test (zweiseitig) über die harmlosen Testfälle; die
   p-Werte aller Tests des Aufrufs (je Lauf echte und harmlose Testfälle) nach Holm korrigiert, alpha = 0,05.
2. Höchstens 1 % der echten Testfälle, die vor dem LLM gemeldet sind (Stufe B), gehen verloren.
3. Fehlalarmanteil FP / (TP + FP) nach dem LLM höchstens 10 %.
4. NOISE für mindestens 99 % der Befunde mit erwartetem NOISE (nicht ausgeliefert, ohne Sicherheitsproblem).
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from owasp_benchmark import EXPECTED_NOISE, evaluate, finding_durations, noise_probability, prefilter_verdicts, \
    read_expected, read_json_file
from statistik import bootstrap_untergrenze, holm, mcnemar_exakt, t_test_einseitig

ALPHA = 0.05
# Erfolgskriterien der R-Tests (Nutzer, 15.12.2026)
MAX_VERLUST_ECHT = 0.01
MAX_FEHLALARMANTEIL = 0.10
MIN_NOISE_ERWARTET = 0.99


def security_dir(run: Path) -> Path:
    return run / "step6-llm-evaluation" / "security"


def load_decisions(run: Path) -> dict[str, dict]:
    return {d["id"]: d for d in json.loads((security_dir(run) / "decisions.json").read_text(encoding="utf-8"))}


def load_items(run: Path) -> dict[str, dict]:
    items = json.loads((security_dir(run) / "items.json").read_text(encoding="utf-8"))
    return {item["id"]: item for item in items["items"]}


def reused_requests(run: Path) -> int:
    summary = read_json_file(run / "step6-llm-evaluation" / "summary.json") or {}
    area = next((a for a in summary.get("areas") or [] if a.get("area") == "security"), {})
    return sum(int((area.get(part) or {}).get("reused_requests") or 0) for part in ("prefilter", "decisions"))


def wall_clock(run: Path) -> float | None:
    summary = read_json_file(run / "step6-llm-evaluation" / "summary.json") or {}
    try:
        return (datetime.fromisoformat(summary["finished"]) - datetime.fromisoformat(summary["started"])).total_seconds()
    except (KeyError, TypeError, ValueError):
        return None


def zeit(ohne: Path, mit: Path, expected_csv: Path, target: Path, mindestens: float, ziehungen: int, seed: int,
         vorfilter_wie: Path | None) -> None:
    items = load_items(mit)
    if set(items) != set(load_items(ohne)):
        raise SystemExit("Die beiden Läufe haben nicht dieselben Einträge im Bereich Sicherheit (items.json).")
    ids = sorted(items)
    dur_o, dur_m = finding_durations(security_dir(ohne), set(ids)), finding_durations(security_dir(mit), set(ids))
    dec_o, dec_m = load_decisions(ohne), load_decisions(mit)
    dropped = {i for i in ids if dec_m.get(i, {}).get("decided_by") == "prefilter"}
    ohne_dauer = [i for i in ids if i not in dur_o["decision"]]
    mit_fehlt = [i for i in ids if i not in dropped and i not in dur_m["decision"]]
    paired = [i for i in ids if i not in set(ohne_dauer) | set(mit_fehlt)]
    n = len(paired)
    fix_o = dur_o["report"] + dur_o["nicht_zugeordnet_s"]
    fix_m = dur_m["report"] + dur_m["nicht_zugeordnet_s"]
    o = [dur_o["decision"][i] + fix_o / n for i in paired]
    t = [dur_m["prefilter"].get(i, 0.0) + (0.0 if i in dropped else dur_m["decision"][i]) + fix_m / n
         for i in paired]
    d = [a - b for a, b in zip(o, t)]
    e = [di - mindestens * oi for di, oi in zip(d, o)]
    total_o, total_m = sum(o), sum(t)
    saving = (total_o - total_m) / total_o

    test_null = t_test_einseitig(d)
    test_min = t_test_einseitig(e)
    share = lambda sums: (sums[0] - sums[1]) / sums[0]  # noqa: E731
    boot_findings = bootstrap_untergrenze([(a, b) for a, b in zip(o, t)], share, ziehungen, seed=seed)
    clusters: dict[str, list[float]] = defaultdict(lambda: [0.0, 0.0])
    for item_id, a, b in zip(paired, o, t):
        data = items[item_id]["data"]
        key = data.get("file") or data.get("package") or item_id
        clusters[key][0] += a
        clusters[key][1] += b
    boot_files = bootstrap_untergrenze(list(clusters.values()), share, ziehungen, seed=seed)

    evaluation = evaluate(mit, read_expected(expected_csv))
    prefilter = evaluation["result"].get("vorfilter") or {}
    real_dropped = (prefilter.get("echt") or {}).get("verworfen")
    tests_lost = (evaluation["result"].get("vorfilter_testfaelle") or {}).get("_gesamt", {}).get("echt_verworfen", 0)

    kept = [i for i in paired if i not in dropped]
    drift = [dur_m["decision"][i] - dur_o["decision"][i] for i in kept]
    kept_o = sum(dur_o["decision"][i] for i in kept)
    labels_differ = [i for i in kept if dec_m.get(i, {}).get("label") != dec_o.get(i, {}).get("label")]
    controls = {
        "drift_behaltene": {"befunde": len(kept), "mittel_s": round(statistics.mean(drift), 3) if drift else None,
                            "median_s": round(statistics.median(drift), 3) if drift else None,
                            "relativ": round(sum(drift) / kept_o, 4) if kept_o else None,
                            "so_gross_wie_ersparnis": abs(sum(drift)) >= abs(total_o - total_m)},
        "labels_behaltene_anders": {"anzahl": len(labels_differ), "beispiele": labels_differ[:20]},
        "uebernommene_anfragen": {"ohne": reused_requests(ohne), "mit": reused_requests(mit)},
        "wanduhr_s": {"ohne": wall_clock(ohne), "mit": wall_clock(mit)},
        "nicht_gepaart": {"ohne_dauer_im_lauf_ohne": len(ohne_dauer), "ohne_entscheidung_im_lauf_mit": len(mit_fehlt)},
    }
    if vorfilter_wie is not None:
        other = prefilter_verdicts(security_dir(vorfilter_wie), load_decisions(vorfilter_wie))
        other_dropped = {i for i, d in load_decisions(vorfilter_wie).items() if d.get("decided_by") == "prefilter"}
        mine = prefilter_verdicts(security_dir(mit), dec_m)
        differences = [abs(noise_probability(mine.get(i) or {}) - noise_probability(other.get(i) or {}))
                       for i in ids if noise_probability(mine.get(i) or {}) is not None
                       and noise_probability(other.get(i) or {}) is not None]
        controls["vorfilter_wie_v1"] = {"lauf": str(vorfilter_wie), "gleiche_verwuerfe": dropped == other_dropped,
                                        "nur_hier": len(dropped - other_dropped), "nur_dort": len(other_dropped - dropped),
                                        "max_abweichung_p_noise": round(max(differences), 6) if differences else None}

    accepted = test_min["p_einseitig"] < ALPHA and real_dropped == 0 and tests_lost == 0
    result = {
        "ohne_vorfilter": str(ohne), "mit_vorfilter": str(mit), "mindestens": mindestens, "alpha": ALPHA,
        "befunde": n, "verworfen": len(dropped & set(paired)),
        "dauer_ohne_s": round(total_o, 1), "dauer_mit_s": round(total_m, 1),
        "ersparnis_s": round(total_o - total_m, 1), "ersparnis_anteil": round(saving, 4),
        "test_gegen_0": _rounded(test_null), "test_gegen_mindestens": _rounded(test_min),
        "bootstrap_befunde": _rounded(boot_findings), "bootstrap_dateien": _rounded(boot_files),
        "echte_befunde_verworfen": real_dropped, "echte_testfaelle_verloren": tests_lost,
        "angenommen": accepted, "kontrollen": controls,
    }
    target.mkdir(parents=True, exist_ok=True)
    (target / "zeit.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with (target / "zeit_befunde.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["id", "datei", "verworfen", "o_s", "p_s", "m_s", "d_s"])
        for item_id, a, b in zip(paired, o, t):
            writer.writerow([item_id, items[item_id]["data"].get("file"), item_id in dropped,
                             round(dur_o["decision"][item_id], 2), round(dur_m["prefilter"].get(item_id, 0.0), 2),
                             round(dur_m["decision"].get(item_id, 0.0) if item_id not in dropped else 0.0, 2),
                             round(a - b, 2)])
    print(f"Befunde {n}, verworfen {result['verworfen']}")
    print(f"Dauer ohne Vorfilter {total_o / 3600:.2f} h, mit {total_m / 3600:.2f} h, "
          f"Ersparnis {(total_o - total_m) / 3600:.2f} h = {saving:.1%}")
    print(f"t-Test H0 Ersparnis <= 0: t = {test_null['t']:.2f}, p = {test_null['p_einseitig']:.3g}")
    print(f"t-Test H0 Ersparnis <= {mindestens:.0%}: t = {test_min['t']:.2f}, p = {test_min['p_einseitig']:.3g}")
    print(f"Bootstrap, untere 95-%-Grenze: über Befunde {boot_findings['untergrenze']:.1%}, "
          f"über Dateien {boot_files['untergrenze']:.1%}")
    print(f"Echte Befunde verworfen: {real_dropped}, echte Testfälle verloren: {tests_lost}")
    print("Kontrollen:", json.dumps(controls, ensure_ascii=False))
    print(f"Angenommen (mehr als {mindestens:.0%} Ersparnis signifikant und kein echter Befund verworfen): {accepted}")


def reasoning(expected_csv: Path, reference: Path, runs: list[Path], target: Path | None) -> None:
    expected = read_expected(expected_csv)
    ref = evaluate(reference, expected)
    entries, p_values = [], []
    for run in runs:
        evaluation = evaluate(run, expected)
        tests = {}
        for kind, real in (("echt", True), ("harmlos", False)):
            better = worse = 0  # der Lauf richtig und die Referenz falsch, und umgekehrt
            for test, (_, is_real, _) in expected.items():
                if is_real != real:
                    continue
                correct_run = evaluation["reported"]["C"][test] == real
                correct_ref = ref["reported"]["C"][test] == real
                better += correct_run and not correct_ref
                worse += correct_ref and not correct_run
            tests[kind] = {"besser": better, "schlechter": worse, "p": mcnemar_exakt(better, worse)}
            p_values.append(tests[kind]["p"])
        entries.append((run, evaluation["result"], tests))
    corrected = iter(holm(p_values))
    report = {"referenz": str(reference), "alpha": ALPHA, "laeufe": []}
    for run, result, tests in entries:
        for kind in ("echt", "harmlos"):
            tests[kind]["p_holm"] = next(corrected)
        overall = result["stages"]["C"]["_gesamt"]
        ref_overall = ref["result"]["stages"]["C"]["_gesamt"]
        lost = result["llm_filter"]["_gesamt"]
        real_before = lost.get("echt_behalten", 0) + lost.get("echt_verworfen", 0)
        noise = [result["ausserhalb"][group] for group in EXPECTED_NOISE]
        noise_share = sum(g["korrekt"] for g in noise) / sum(g["anzahl"] for g in noise)
        criteria = {
            "1_fpr_signifikant_unter_referenz": overall["FPR"] < ref_overall["FPR"]
            and tests["harmlos"]["besser"] > tests["harmlos"]["schlechter"] and tests["harmlos"]["p_holm"] < ALPHA,
            "2_hoechstens_1_prozent_echte_verloren": lost.get("echt_verworfen", 0) <= MAX_VERLUST_ECHT * real_before,
            "3_fehlalarmanteil_hoechstens_10_prozent": overall["Fehlalarmanteil"] <= MAX_FEHLALARMANTEIL,
            "4_noise_mindestens_99_prozent": noise_share >= MIN_NOISE_ERWARTET,
        }
        report["laeufe"].append({
            "lauf": str(run), "modell": result.get("decision_model"),
            "C": {k: overall[k] for k in ("TPR", "FPR", "Score", "Fehlalarmanteil")},
            "referenz_C": {k: ref_overall[k] for k in ("TPR", "FPR", "Score", "Fehlalarmanteil")},
            "mcnemar": tests, "echte_verloren": lost.get("echt_verworfen", 0), "echte_vor_llm": real_before,
            "noise_erwartet_anteil": round(noise_share, 4), "kriterien": criteria,
            "alle_erfuellt": all(criteria.values())})
    text = json.dumps(report, indent=2, ensure_ascii=False)
    if target is not None:
        target.mkdir(parents=True, exist_ok=True)
        (target / "reasoning.json").write_text(text + "\n", encoding="utf-8")
    print(text)


def _rounded(data: dict) -> dict:
    return {key: round(value, 6) if isinstance(value, float) else value for key, value in data.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="befehl", required=True)
    z = commands.add_parser("zeit", help="Test V2: Zeitersparnis durch den Vorfilter")
    z.add_argument("ohne", type=Path)
    z.add_argument("mit", type=Path)
    z.add_argument("expected", type=Path)
    z.add_argument("ziel", type=Path)
    z.add_argument("--mindestens", type=float, default=0.10)
    z.add_argument("--ziehungen", type=int, default=10000)
    z.add_argument("--seed", type=int, default=1)
    z.add_argument("--vorfilter-wie", type=Path)
    r = commands.add_parser("reasoning", help="R-Tests: Erfolgskriterien gegen einen Referenzlauf")
    r.add_argument("expected", type=Path)
    r.add_argument("referenz", type=Path)
    r.add_argument("laeufe", type=Path, nargs="+")
    r.add_argument("--ziel", type=Path)
    args = parser.parse_args()
    expand = lambda path: path.expanduser() if path is not None else None  # noqa: E731
    if args.befehl == "zeit":
        zeit(expand(args.ohne), expand(args.mit), expand(args.expected), expand(args.ziel), args.mindestens,
             args.ziehungen, args.seed, expand(args.vorfilter_wie))
    else:
        reasoning(expand(args.expected), expand(args.referenz), [expand(run) for run in args.laeufe],
                  expand(args.ziel))


if __name__ == "__main__":
    main()
