"""Zwischenstand eines laufenden Tests am OWASP Benchmark und die Abbruchregeln (benchmarkJava.qmd, Nutzer, 15.12.2026).

Aufruf (nur Standardbibliothek; liest den Lauf nur, solange --abbrechen nicht gesetzt ist):
  python3 zwischenstand.py <Ordner des Laufs> <expectedresults-1.2.csv> --test R2
                           [--beobachten 15] [--abbrechen] [--ziel <Ordner>]

--test bestimmt, welche Regeln gelten (R1, R2, R3, R4, weitere R-Tests wie R2, V1, V2):
- A1 (R2 bis R4): Kriterium 2 sicher verfehlt. Mehr als 1 % der echten Testfälle aus Stufe B sind sicher verloren:
  alle ihre Befunde sind entschieden, keiner ist REAL. Dieselbe Grenze wie vergleich.py (verloren <= 0,01 * n).
- A2 (R2 bis R4): Kriterium 4 sicher verfehlt. So viele Befunde mit erwartetem NOISE (nicht ausgeliefert, ohne
  Sicherheitsproblem) haben ein anderes Label, dass 99 % nicht mehr erreichbar sind. Befunde ohne gültige Antwort
  (decided_by default) zählen nicht, dafür gibt es C1.
- A4 (V2): Der Vorfilter verwirft einen Befund eines echten Testfalls (NOISE mit mindestens --schwelle).
- B1 (R2 bis R4): Die ersten 100 entschiedenen Befunde brauchen im Mittel mehr als 45 s (Summe aller Anfragen je
  Befund, mit Wiederholungen; die erste mit der Ladezeit). Geprüft, sobald diese 100 Befunde entschieden sind.
- C1 (alle): Die letzten 5 Anfragen (Vorfilter oder Entscheidung) hintereinander ohne Antwort oder ohne gültige
  Entscheidung. Technisch: unterbrechen, beheben, mit --resume fortsetzen.
- C2 (alle): Ein geladenes Modell läuft laut `ollama ps` nicht zu 100 % auf der GPU. Technisch: frisch starten.
Nicht verwendet (Nutzer, 15.12.2026): A3 (Fehlalarmanteil) und A5 (V1); A3 wird nur angezeigt.

Live-Entscheidungen: aus decisions.json, wenn es sie gibt (am Ende oder nach einem Abbruch geschrieben), sonst aus
requests/NNN-decision.json wie im Tool (decide.py): eine Antwort ist gültig mit Label und Begründung, vollständig
mit Titel und bei REAL einer Empfehlung. Ein Befund gilt als entschieden mit einer vollständigen Antwort oder nach
allen Versuchen (--retries + 1); ohne gültige Antwort dann REAL (default).

--beobachten N: prüft alle N Minuten, bis der Lauf fertig ist, nicht mehr läuft oder eine Regel auslöst.
--abbrechen: dann schickt es SIGINT (wie Ctrl-C) an den Prozess des Laufs im Container code-analysis-scheduler.
Das Tool schreibt daraufhin decisions.json mit allem, was entschieden ist. Ohne --abbrechen nur eine Meldung.
--ziel: schreibt zwischenstand.json nach jeder Prüfung und abbruch.json beim Abbruch.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import statistics
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

from owasp_benchmark import EXPECTED_NOISE, ITEM_ID, LOG_NAME, TEST_FILE, benchmark_cwes, finding_durations, \
    noise_probability, outside_group, prefilter_verdicts, read_expected, read_json_file

CONTAINER = "code-analysis-scheduler"
LABELS = ("REAL", "FALSE_POSITIVE", "NOISE")
MAX_VERLUST_ECHT = 0.01  # Kriterium 2 der R-Tests, wie vergleich.py
MIN_NOISE_ERWARTET = 0.99  # Kriterium 4 der R-Tests
MAX_FEHLALARMANTEIL = 0.10  # Kriterium 3, nur angezeigt (A3 nicht verwendet)
B1_BEFUNDE, B1_MAX_MITTEL_S = 100, 45.0  # Grenze des Nutzers, 15.12.2026
C1_ANFRAGEN = 5
REGELN_R = ("A1", "A2", "B1", "C1", "C2")


def regeln_fuer(test: str) -> tuple[str, ...]:
    if test == "R1":  # Grundlage für V1 und V2: läuft vollständig
        return "C1", "C2"
    if re.fullmatch(r"R\d+", test):
        return REGELN_R
    if test == "V1":
        return "C1", "C2"
    if test == "V2":
        return "A4", "C1", "C2"
    raise SystemExit(f"--test {test}: erwartet R1, R2, R3, ... V1 oder V2")


# --- Entscheidungen eines laufenden Laufs ---

def answer_entries(log: dict, ids: list[str]) -> dict[str, dict]:
    """Die Einträge einer Antwort je Kennung (eine Frage, eine Antwort: sie gehören zusammen, wie im Tool)."""
    try:
        written = json.loads(((log.get("response") or {}).get("message") or {}).get("content") or "")
    except ValueError:
        return {}
    entries = [entry for entry in (written or {}).get("decisions") or [] if isinstance(entry, dict)] \
        if isinstance(written, dict) else []
    if len(ids) == 1 and len(entries) == 1:
        return {ids[0]: entries[0]}
    return {entry.get("id"): entry for entry in entries if entry.get("id") in ids}


def judge(entry: dict | None) -> dict | None:
    """Gültig (Label, Begründung) und vollständig (Titel, bei REAL Empfehlung), wie decide.validate und _take."""
    if not entry:
        return None
    label = str(entry.get("label") or "").strip().upper()
    text = {name: str(entry.get(name) or "").strip() for name in ("reason", "title", "recommendation")}
    if label not in LABELS or not text["reason"]:
        return None
    return {"label": label, "complete": bool(text["title"]) and (label != "REAL" or bool(text["recommendation"]))}


def live_decisions(security: Path, retries: int) -> tuple[dict[str, dict], str, list[str]]:
    """Entscheidungen je Kennung, ihre Quelle und die Kennungen in der Reihenfolge der ersten Anfrage."""
    attempts: dict[str, list[dict | None]] = defaultdict(list)
    for path in sorted((security / "requests").glob("*-decision.json")):
        log = read_json_file(path)
        if not isinstance(log, dict):
            continue
        user = next((m.get("content") or "" for m in (log.get("request") or {}).get("messages") or []
                     if m.get("role") == "user"), "")
        ids = list(dict.fromkeys(ITEM_ID.findall(user)))
        entries = answer_entries(log, ids) if log.get("response") else {}
        for item_id in ids:
            attempts[item_id].append(judge(entries.get(item_id)))
    order = list(attempts)
    stored = read_json_file(security / "decisions.json")
    if isinstance(stored, list):
        return {d["id"]: d for d in stored if isinstance(d, dict) and "id" in d}, "decisions.json", order
    decisions: dict[str, dict] = {}
    for item_id, tries in attempts.items():
        valid = [t for t in tries if t]
        complete = [t for t in valid if t["complete"]]
        if complete:
            decisions[item_id] = {"label": complete[-1]["label"], "decided_by": "model"}
        elif len(tries) > retries:  # alle Versuche verbraucht
            decisions[item_id] = ({"label": valid[-1]["label"], "decided_by": "model"} if valid
                                  else {"label": "REAL", "decided_by": "default"})
    return decisions, "requests", order


def label_of(item_id: str, decisions: dict, duplicates: dict) -> dict | None:
    return decisions.get(duplicates.get(item_id, item_id))


# --- Prüfung ---

def check(run_dir: Path, expected: dict, test: str, *, retries: int, threshold: float) -> dict:
    regeln = regeln_fuer(test)
    findings = json.loads((run_dir / "step3-static-analysis" / "findings.json").read_text(encoding="utf-8"))
    step6 = run_dir / "step6-llm-evaluation"
    security = step6 / "security"
    items = json.loads((security / "items.json").read_text(encoding="utf-8"))
    item_ids = [item["id"] for item in items["items"]]
    duplicates = items["duplicates"]
    in_security = set(item_ids) | set(duplicates)
    decisions, source, order = live_decisions(security, retries)

    # Testfälle (Stufe B) mit den behaltenen Befunden ihrer passenden Einträge
    tests: dict[str, set[str]] = defaultdict(set)
    for index, finding in enumerate(findings):
        match = TEST_FILE.search(finding.get("file") or "")
        finding_id = f"S-{index + 1:04d}"
        if not match or match.group(1) not in expected or finding_id not in in_security:
            continue
        if expected[match.group(1)][2] in benchmark_cwes(finding):
            tests[match.group(1)].add(duplicates.get(finding_id, finding_id))
    counted = set().union(*tests.values()) if tests else set()
    real = {t: ids for t, ids in tests.items() if expected[t][1]}
    harmless = {t: ids for t, ids in tests.items() if not expected[t][1]}

    def decided(ids: set[str]) -> bool:
        return all(i in decisions for i in ids)

    def any_real(ids: set[str]) -> bool:
        return any((decisions.get(i) or {}).get("label") == "REAL" for i in ids)

    lost = sorted(t for t, ids in real.items() if decided(ids) and not any_real(ids))
    fp = sorted(t for t, ids in harmless.items() if any_real(ids))
    max_lost = MAX_VERLUST_ECHT * len(real)

    noise_ids = [item["id"] for item in items["items"]
                 if item["id"] not in counted and outside_group(item["data"])[0] in EXPECTED_NOISE]
    noise_decided = [i for i in noise_ids if i in decisions and decisions[i].get("decided_by") != "default"]
    not_noise = [i for i in noise_decided if decisions[i].get("label") != "NOISE"]
    max_not_noise = math.floor(len(noise_ids) * (1 - MIN_NOISE_ERWARTET) + 1e-9)

    durations = finding_durations(security, set(item_ids))
    decision_s = durations["decision"]
    finished = [i for i in order if i in decisions and i in decision_s]
    first = order[:B1_BEFUNDE]
    b1_ready = len(first) == B1_BEFUNDE and all(i in decisions for i in first)
    b1_mean = statistics.mean(decision_s[i] for i in first) if b1_ready else None

    verdicts = prefilter_verdicts(security, decisions if source == "decisions.json" else {})
    real_ids = set().union(*real.values()) if real else set()
    dropped_real = sorted(i for i in real_ids if (noise_probability(verdicts.get(i) or {}) or 0.0) >= threshold)

    streak = failed_streak(security)
    gpu = ollama_gpu()

    def rule(name: str, value, limit, triggered: bool, ready: bool = True) -> dict:
        return {"regel": name, "aktiv": name in regeln, "wert": value, "grenze": limit,
                "ausgeloest": bool(ready and triggered and name in regeln), "bereit": ready}

    rules = [
        rule("A1", len(lost), f"> {max_lost:.2f} von {len(real)} echten Testfällen sicher verloren", len(lost) > max_lost),
        rule("A2", len(not_noise), f"> {max_not_noise} von {len(noise_ids)} mit erwartetem NOISE nicht NOISE",
             len(not_noise) > max_not_noise),
        rule("A3", len(fp), "nur angezeigt: ab 145 Fehlalarmen ist Kriterium 3 sicher verfehlt", False),
        rule("A4", len(dropped_real), f"> 0 verworfene Befunde echter Testfälle (NOISE >= {threshold})",
             len(dropped_real) > 0),
        rule("B1", None if b1_mean is None else round(b1_mean, 1),
             f"> {B1_MAX_MITTEL_S:.0f} s im Mittel über die ersten {B1_BEFUNDE} Befunde",
             b1_mean is not None and b1_mean > B1_MAX_MITTEL_S, ready=b1_ready),
        rule("C1", streak, f">= {C1_ANFRAGEN} Anfragen hintereinander ohne gültige Antwort", streak >= C1_ANFRAGEN),
        rule("C2", gpu, "ein geladenes Modell nicht zu 100 % auf der GPU", gpu not in (None, "100% GPU", "kein Modell"),
             ready=gpu is not None),
    ]

    mean_s = statistics.mean(decision_s[i] for i in finished) if finished else None
    open_items = len([i for i in item_ids if i not in decisions])
    summary = read_json_file(step6 / "summary.json")
    done = isinstance(summary, dict) and source == "decisions.json"
    return {
        "zeit": datetime.now(timezone.utc).isoformat(timespec="seconds"), "lauf": str(run_dir), "test": test,
        "regeln_aktiv": list(regeln), "quelle": source, "fertig": done,
        "fortschritt": {"befunde": len(item_ids), "entschieden": len(item_ids) - open_items,
                        "vorfilter_beantwortet": len(verdicts), "mittel_s": round(mean_s, 1) if mean_s else None,
                        "rest_h": round(open_items * mean_s / 3600, 1) if mean_s and not done else None,
                        "ende_etwa": (datetime.now().astimezone() + timedelta(seconds=open_items * mean_s))
                        .strftime("%a %d.%m. %H:%M") if mean_s and not done else None},
        "regeln": rules,
        "details": {"verlorene_echte_testfaelle": lost, "erwartetes_noise_anders": not_noise,
                    "fehlalarme": len(fp), "verworfene_echte_befunde": dropped_real},
    }


def failed_streak(security: Path) -> int:
    """Anfragen ohne Antwort oder ohne gültige Entscheidung am Ende des Protokolls, hintereinander."""
    logs = []
    for path in (security / "requests").glob("*.json"):
        match = LOG_NAME.match(path.name)
        if match and match.group(2) in ("prefilter", "decision"):
            logs.append((int(match.group(1)), match.group(2), path))
    streak = 0
    for _, kind, path in sorted(logs, reverse=True):
        log = read_json_file(path)
        if not isinstance(log, dict):
            break
        if kind == "decision" and log.get("endpoint") != "/api/chat":  # Läufe vor dem Umbau: nicht prüfbar
            break
        if kind == "prefilter":
            ok = bool(log.get("response")) and not log.get("error")
        else:
            user = next((m.get("content") or "" for m in (log.get("request") or {}).get("messages") or []
                         if m.get("role") == "user"), "")
            ids = list(dict.fromkeys(ITEM_ID.findall(user)))
            entries = answer_entries(log, ids) if log.get("response") else {}
            ok = any(judge(entries.get(i)) for i in ids)
        if ok:
            break
        streak += 1
    return streak


def ollama_gpu() -> str | None:
    """PROCESSOR aus `ollama ps` für die geladenen Modelle; None, wenn ollama nicht erreichbar ist."""
    try:
        out = subprocess.run(["ollama", "ps"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    if out.returncode != 0:
        return None
    lines = [line for line in out.stdout.splitlines()[1:] if line.strip()]
    if not lines:
        return "kein Modell"
    shares = {re.search(r"(\d+%(?:/\d+%)? (?:CPU/GPU|GPU|CPU))", line).group(1) if re.search(
        r"(\d+%(?:/\d+%)? (?:CPU/GPU|GPU|CPU))", line) else "unbekannt" for line in lines}
    return "100% GPU" if shares == {"100% GPU"} else ", ".join(sorted(shares))


# --- Abbruch ---

def run_process(run_dir: Path) -> int | None:
    """Die PID des Laufs (code-analysis --evaluate <Ordner>) im Container, über /proc (ps fehlt im Image)."""
    script = 'for p in /proc/[0-9]*; do printf "%s\\t" "${p#/proc/}"; tr "\\0\\n" "\\t " < "$p/cmdline" 2>/dev/null; ' \
             'echo; done'
    try:
        out = subprocess.run(["docker", "exec", CONTAINER, "sh", "-c", script], capture_output=True, text=True,
                             timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    for line in out.stdout.splitlines():
        pid, *args = [part for part in line.split("\t") if part] or [""]
        if not pid.isdigit() or "--evaluate" not in args or not any(Path(a).name == "code-analysis" for a in args):
            continue
        position = args.index("--evaluate") + 1
        target = Path(args[position]) if position < len(args) else None
        if target is not None and target.name == run_dir.name and target.parent.name == run_dir.parent.name:
            return int(pid)
    return None


def interrupt(run_dir: Path, wait_s: int = 180) -> str:
    """SIGINT an den Lauf, wie Ctrl-C; wartet, bis der Prozess beendet ist (das Tool schreibt decisions.json)."""
    pid = run_process(run_dir)
    if pid is None:
        return "kein laufender Prozess für diesen Lauf gefunden"
    sent = subprocess.run(["docker", "exec", CONTAINER, "sh", "-c", f"kill -INT {pid}"], capture_output=True,
                          text=True, timeout=30)  # kill der Shell: das Image hat kein eigenes kill
    if sent.returncode != 0:
        return f"SIGINT an Prozess {pid} nicht gesendet ({sent.stderr.strip()}): von Hand mit Ctrl-C abbrechen"
    for _ in range(wait_s // 5):
        time.sleep(5)
        alive = subprocess.run(["docker", "exec", CONTAINER, "sh", "-c", f"test -d /proc/{pid}"],
                               capture_output=True, timeout=30)
        if alive.returncode != 0:
            return f"Prozess {pid} nach SIGINT beendet"
    return f"Prozess {pid} läuft nach {wait_s} s noch: von Hand mit Ctrl-C abbrechen"


def notify(text: str) -> None:
    subprocess.run(["osascript", "-e", f"display notification {json.dumps(text)} with title \"Benchmark\""],
                   capture_output=True, timeout=30)


# --- Ausgabe ---

def print_status(status: dict) -> None:
    p = status["fortschritt"]
    print(f"\n{status['zeit']}  {status['test']}  {Path(status['lauf']).name}  (Quelle: {status['quelle']})")
    print(f"  entschieden {p['entschieden']} von {p['befunde']}, Vorfilter beantwortet {p['vorfilter_beantwortet']}, "
          f"im Mittel {p['mittel_s']} s je Befund"
          + (f", Rest etwa {p['rest_h']} h, Ende etwa {p['ende_etwa']}" if p["rest_h"] is not None else ""))
    for r in status["regeln"]:
        state = "AUSGELÖST" if r["ausgeloest"] else ("noch nicht prüfbar" if not r["bereit"] else "ok")
        print(f"  {r['regel']} {'aktiv' if r['aktiv'] else 'info '}  {state:<18} Wert {r['wert']}  ({r['grenze']})")


def write(target: Path | None, name: str, data: dict) -> None:
    if target is not None:
        target.mkdir(parents=True, exist_ok=True)
        (target / name).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("lauf", type=Path)
    parser.add_argument("expected", type=Path)
    parser.add_argument("--test", required=True)
    parser.add_argument("--beobachten", type=float, metavar="MINUTEN")
    parser.add_argument("--abbrechen", action="store_true")
    parser.add_argument("--ziel", type=Path)
    parser.add_argument("--retries", type=int, default=2, help="[llm.reasoning] retries (Voreinstellung 2)")
    parser.add_argument("--schwelle", type=float, default=0.8, help="[llm.prefilter] min_probability")
    args = parser.parse_args()
    run_dir, expected = args.lauf.expanduser().resolve(), read_expected(args.expected.expanduser())
    missing_process = 0
    while True:
        status = check(run_dir, expected, args.test, retries=args.retries, threshold=args.schwelle)
        print_status(status)
        write(args.ziel, "zwischenstand.json", status)
        triggered = [r["regel"] for r in status["regeln"] if r["ausgeloest"]]
        if triggered:
            text = f"{args.test}: Regel {', '.join(triggered)} ausgelöst"
            if args.abbrechen:
                status["abbruch"] = {"regeln": triggered, "ergebnis": interrupt(run_dir)}
                text += f", {status['abbruch']['ergebnis']}"
                write(args.ziel, "abbruch.json", status)
            print(f"\n{text}")
            notify(text)
            return 1
        if status["fertig"]:
            notify(f"{args.test}: Lauf fertig, keine Regel ausgelöst")
            return 0
        if args.beobachten is None:
            return 0
        missing_process = missing_process + 1 if run_process(run_dir) is None else 0
        if missing_process >= 2:
            print("\nDer Lauf läuft nicht (mehr) und ist nicht fertig.")
            notify(f"{args.test}: Lauf läuft nicht mehr")
            return 2
        time.sleep(args.beobachten * 60)


if __name__ == "__main__":
    sys.exit(main())
