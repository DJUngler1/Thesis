# Quellenvorschläge

Diese Vorschläge sind **ungeprüft**. Sie stammen aus einer Websuche, und die Angaben zu Autoren, Jahr und Inhalt beruhen nur auf Titel und Abstract bzw. der Landingpage. Verwendet werden darf nur, was der Nutzer gelesen und über Zotero zu `references.bib` hinzugefügt hat.

Bereits in `references.bib`: `kumarBiggerIsntAlways2026`, `pereiraCRBenchEvaluatingRealWorld2026`.

## Recherche vom 2026-10-09

### A. Überblick und Literaturreviews (Fragen 1 und 4 im Exposé: Eignung von KI-Assistenten, geeignete Modelle)

-   Kaniewski, S., Schmidt, F., Enzweiler, M., Menth, M. & Heer, T. (2025). *A Systematic Literature Review on Detecting Software Vulnerabilities with Large Language Models*. arXiv:2507.22659. https://arxiv.org/abs/2507.22659
    Aktuellstes Review (263 Studien, 01/2020–11/2025) mit Taxonomie der Ansätze und Hinweis auf die schlechte Vergleichbarkeit der Studien.
-   Zhou, X., Cao, S., Sun, X. & Lo, D. (2024). *Large Language Model for Vulnerability Detection and Repair: Literature Review and the Road Ahead*. https://arxiv.org/abs/2404.02525 (ACM-Version: https://dl.acm.org/doi/10.1145/3708522, Venue-Angabe dort prüfen)
    Review über 58 Studien zu Erkennung und Behebung von Sicherheitslücken mit LLMs, geeignet für die Einordnung der Ansätze (Prompting, Fine-Tuning).
-   Ding, Y. et al. (2025, arXiv 2024). *Vulnerability Detection with Code Language Models: How Far Are We?* (PrimeVul, ICSE 2025). https://arxiv.org/abs/2403.18624
    Zeigt, dass bestehende Benchmarks die Leistung stark überschätzen (F1 68,26 % auf BigVul vs. 3,09 % auf PrimeVul) und ist damit zentral für eine kritische Einordnung der Zuverlässigkeit.

### B. LLMs für Code-Review und Qualitätsmängel (Frage 1, Qualität)

-   Cihan, U., İçöz, A., Haratian, V. & Tüzün, E. (2025). *Evaluating Large Language Models for Code Review*. arXiv:2505.20206. https://arxiv.org/abs/2505.20206
    Vergleicht GPT-4o und Gemini 2.0 Flash bei der Erkennung fehlerhaften Codes (ca. 64–69 % Genauigkeit mit Kontext) und liefert Vergleichswerte für die eigenen KPIs.
-   Cihan, U., Haratian, V., İçöz, A. et al. (2025, arXiv 2024). *Automated Code Review In Practice* (ICSE 2025, SEIP). https://arxiv.org/abs/2412.18531
    Industriestudie mit 4.335 Pull Requests, in der 73,8 % der LLM-Kommentare umgesetzt wurden, aber auch fehlerhafte und irrelevante Kommentare auftraten, also gut für Fähigkeiten und Limitationen in der Praxis.
-   Zeng, Z. et al. (2025). *SWR-Bench: Assessing LLM Performance in Real-World Code Review Comment Generation*. arXiv:2509.01494. https://arxiv.org/abs/2509.01494
    Benchmark mit 1.000 geprüften Pull Requests, laut Abstract schneiden bestehende automatische Review-Systeme darauf schwach ab.
-   *An evaluation study of large language models for addressing code quality issues* (Empirical Software Engineering, 2026). https://link.springer.com/article/10.1007/s10664-026-10858-8
    Untersucht, wie LLMs von SonarQube gemeldete Qualitätsmängel beheben, nützlich als Verbindung zwischen klassischer Analyse und LLMs. **Autoren und Details nicht geprüft** (Springer-Seite war nicht abrufbar).

### C. LLM kombiniert mit statischer Analyse und Fehlalarme (Frage 1, Effizienz, KPI „max. 10 % Fehlalarme“, Abgrenzung zu bestehenden Lösungen)

-   Li, Z., Dutta, S. & Naik, M. (2024/2025). *IRIS: LLM-Assisted Static Analysis for Detecting Security Vulnerabilities*. arXiv:2405.17238. https://arxiv.org/abs/2405.17238
    Hybridansatz, der mit GPT-4 55 von 120 Java-Schwachstellen findet (CodeQL: 27) und damit den Vergleich mit klassischen Tools abdeckt.
-   Du, X. et al. (2026). *Reducing False Positives in Static Bug Detection with LLMs: An Empirical Study in Industry*. arXiv:2601.18844. https://arxiv.org/abs/2601.18844
    Industriestudie (Tencent), nach der LLMs 94–98 % der Fehlalarme statischer Analyse eliminieren, und liefert Zahlen zu Aufwand und Kosten pro Meldung.
-   Keltek, M., Hu, R., Fani Sani, M. & Li, Z. (2024). *Boosting Cybersecurity Vulnerability Scanning based on LLM-supported Static Application Security Testing*. arXiv:2409.15735. https://arxiv.org/abs/2409.15735
    Beschreibt LSAST mit lokal betreibbarem LLM und Wissensabruf, also ein verwandter Ansatz zur lokalen Bereitstellung (Anforderung im Exposé). Laut Abstract „under review“, Status prüfen.

### D. Lokale vs. Cloud-Modelle (Anforderung: LLM austauschbar, lokal deploybar)

-   Park, S., Ko, G. & Cho, H. (2025). *On the Effectiveness of Instruction-Tuning Local LLMs for Identifying Software Vulnerabilities* (MobiSec 2025). https://arxiv.org/abs/2512.20062
    Vergleicht lokale instruction-getunte Modelle mit API-Modellen bei der CWE-Klassifikation und stützt die Begründung für lokal betriebene LLMs.

### E. Standards und Klassifikationen (Fragen „Qualitätsstandards“ und „Einstufung von Sicherheitslücken“)

Primärquellen (Normen und Spezifikationen), Zitierweise in Zotero noch festlegen:

-   ISO/IEC (2023). *ISO/IEC 25010:2023 Systems and software engineering – Systems and software Quality Requirements and Evaluation (SQuaRE) – Product quality model*. https://www.iso.org/standard/78176.html
    Produktqualitätsmodell mit neun Merkmalen (u. a. Security, Maintainability, Reliability) als Grundlage für das Regelwerk. Die Norm ist kostenpflichtig, Zugriff über die Hochschule klären.
-   MITRE. *Common Weakness Enumeration (CWE)*. https://cwe.mitre.org/
    Standardklassifikation für Schwächentypen in Software, passend für die Zuordnung der Befunde des Tools.
-   FIRST. *Common Vulnerability Scoring System (CVSS)*. https://www.first.org/cvss/
    Standard zur Schweregradbewertung (Low bis Critical) und damit Grundlage für „als kritisch eingestufte Sicherheitslücken“ in den KPIs. Version (3.1 oder 4.0) festlegen.
-   OWASP. *OWASP Top 10*. https://owasp.org/www-project-top-ten/
    Etablierte Kategorisierung der häufigsten Risiken für Webanwendungen. Die aktuelle Ausgabe ist zu prüfen.

### F. Testabdeckung und Mutation Testing (Schritt 5 des Tools, `testAnalysis.qmd`)

Vorgeschlagen am 13.11.2026. Die Angaben stammen aus den Verlagsdaten bzw. dblp, die Volltexte habe ich noch nicht gelesen.

-   Gopinath, R., Alipour, A., Ahmed, I., Jensen, C. & Groce, A. (2015). *How hard does mutation analysis have to be, anyway?* 26th IEEE International Symposium on Software Reliability Engineering (ISSRE 2015), S. 216–227. https://doi.org/10.1109/ISSRE.2015.7381815
    Zeigt laut Zusammenfassung, dass eine kleine, feste Stichprobe von Mutanten unabhängig von der Programmgröße ähnliche Ergebnisse liefert wie die vollständige Analyse. Könnte die Stichprobe im Mutation Testing stützen.
-   Zhang, L., Hou, S.-S., Hu, J.-J., Xie, T. & Mei, H. (2010). *Is operator-based mutant selection superior to random mutant selection?* ICSE 2010, S. 435–444. https://doi.org/10.1145/1806799.1806863
    Vergleicht operatorbasierte mit zufälliger Auswahl von Mutanten und findet keinen Vorteil der operatorbasierten. Ebenfalls zur Begründung einer Zufallsstichprobe.
-   Papadakis, M., Kintis, M., Zhang, J., Jia, Y., Le Traon, Y. & Harman, M. (2019). *Mutation Testing Advances: An Analysis and Survey*. Advances in Computers 112, Kapitel 6, Elsevier. Postprint: https://orbilu.uni.lu/handle/10993/31612
    Überblick über Mutation Testing, Kostensenkung (u. a. Stichproben) und Kennzahlen wie den Mutation Score. Die DOI muss noch über ScienceDirect ermittelt werden.
-   Inozemtseva, L. & Holmes, R. (2014). *Coverage is not strongly correlated with test suite effectiveness*. ICSE 2014, S. 435–445. https://doi.org/10.1145/2568225.2568271
    Untersucht, wie gut Testabdeckung die Wirksamkeit einer Testsuite (gemessen mit Mutanten) vorhersagt. Begründet, warum das Tool neben der Abdeckung auch Mutation Testing misst und keine Mindestabdeckung vorgibt.

## Recherche vom 2026-11-18

### G. Bedrohungsmodellierung (Schritt 6: Bedrohungsmodell als Kontext für die Entscheidungen, `llmEvaluation.qmd`)

Anlass: Im libgdx-Lauf waren 1.512 von 2.527 Security-Entscheidungen unsicher, meist weil unklar war, welche Eingaben ein Angreifer kontrolliert. Autor, Jahr und Titel habe ich jeweils auf der Seite des Herausgebers, auf arXiv oder über Crossref geprüft. Die Volltexte habe ich nicht gelesen; die Sätze zur Relevanz beruhen auf Abstract bzw. Landingpage.

Grundlagen:

-   Braiterman, Z., Shostack, A., Marcil, J., de Vries, S., Michlin, I., Wuyts, K., Hurlbut, R., Schoenfield, B. S. E., Scott, F., Coles, M., Romeo, C., Miller, A., Tarandach, I., Douglen, A. & French, M. (o. J., laut Sekundärquellen 2020). *Threat Modeling Manifesto*. https://www.threatmodelingmanifesto.org/
    Definiert Threat Modeling als „analyzing representations of a system to highlight concerns about security and privacy characteristics“ und nennt vier Leitfragen („What are we working on?“ …); das Jahr steht nicht auf der Seite.
-   Shostack, A. (2014). *Threat Modeling: Designing for Security*. Wiley, 624 S., ISBN 978-1-118-80999-0. https://wiley-vch.de/de/fachgebiete/computer-und-informatik/threat-modeling-978-1-118-80999-0
    Standardwerk zu Methoden der Bedrohungsmodellierung (u. a. STRIDE, Datenflussdiagramme mit Vertrauensgrenzen), geeignet als Hauptquelle für den Begriff.
-   Shostack, A. (2024). *Understanding the Four-Question Framework for Threat Modeling*. Shostack + Associates White Paper #5, November 2024. https://shostack.org/files/papers/The_Four_Question_Framework.pdf
    Erklärt die vier Fragen, aus denen sich die drei Fragen des Tools ableiten lassen (die erste Frage „What are we working on?“). White Paper, kein begutachteter Text.
-   OWASP Cheat Sheet Series Team (o. J.). *Threat Modeling Cheat Sheet*. https://cheatsheetseries.owasp.org/cheatsheets/Threat_Modeling_Cheat_Sheet.html
    Praxisanleitung, nach der das Systemmodell eine „clear view of trust boundaries, data flows, data stores, processes“ geben soll. Stützt die Frage nach den Vertrauensgrenzen; Stand der Seite beim Zitieren angeben.
-   Microsoft (2017, aktualisiert 2026). *Threats – Microsoft Threat Modeling Tool*. Microsoft Learn. https://learn.microsoft.com/en-us/azure/security/develop/threat-modeling-tool-threats
    Primärquelle für die STRIDE-Kategorien (Spoofing, Tampering, Repudiation, Information Disclosure, Denial of Service, Elevation of Privilege). Nur nötig, falls STRIDE in der Arbeit vorkommt.
-   Souppaya, M. & Scarfone, K. (2016). *Guide to Data-Centric System Threat Modeling*. NIST SP 800-154, Initial Public Draft. https://csrc.nist.gov/pubs/sp/800/154/ipd
    Beschreibt Threat Modeling als Form der Risikobewertung („examines the attack and defense aspects of an entity“). Achtung: bis heute nur ein Entwurf, laut NIST-Seite soll er finalisiert werden.

Überblick:

-   Xiong, W. & Lagerström, R. (2019). *Threat modeling – A systematic literature review*. Computers & Security 84, S. 53–69. https://doi.org/10.1016/j.cose.2019.03.010
    Systematisches Review zu Methoden der Bedrohungsmodellierung. Die Angaben habe ich über Crossref geprüft, die Verlagsseite war nicht abrufbar. Laut Sekundärquellen wertet das Review 54 Arbeiten aus, das ist noch zu prüfen.

LLMs und Bedrohungsmodelle (zur Frage, ob das Tool das Bedrohungsmodell erzeugen kann):

-   Elsharef, I., Zeng, Z. & Gu, Z. (2024). *Facilitating Threat Modeling by Leveraging Large Language Models*. Workshop on AI Systems with Confidential Computing (AISCC) 2024, NDSS. https://dx.doi.org/10.14722/aiscc.2024.23016
    Ein offenes LLM beantwortet Fragen der Bedrohungsmodellierung anhand von Designdokumenten; laut Abstract erfüllten über 75 % der Antworten die Erwartungen menschlicher Prüfer, mit RAG besser. Stützt den Ansatz „Entwurf aus Doku erzeugen, Mensch prüft“.
-   Munshi, S., Pathak, S., Ghatode, S., Priyadarshini, T., Chandramouleeswaran, D. & Rana, A. (2025). *ACSE-Eval: Can LLMs threat model real-world cloud infrastructure?* arXiv:2505.11565. https://arxiv.org/abs/2505.11565
    Benchmark mit 100 AWS-Szenarien zur Bewertung LLM-erzeugter Bedrohungsmodelle; zeigt laut Abstract deutliche Unterschiede zwischen Modellen. Eingereicht bei NeurIPS 2025, Status prüfen.
-   AbdulGhaffar, A. & Matrawy, A. (2025). *LLMs' Suitability for Network Security: A Case Study of STRIDE Threat Modeling*. arXiv:2505.04101 (Konferenzbeitrag, 6 S.). https://arxiv.org/abs/2505.04101
    Fünf LLMs ordnen 5G-Bedrohungen STRIDE zu; die Autoren folgern, dass LLMs vor dem Einsatz angepasst werden müssen. Spricht dafür, ein erzeugtes Bedrohungsmodell nicht ungeprüft zu übernehmen.

Kontext bei der LLM-Triage statischer Befunde (zur Frage, warum das Entscheidungsmodell mehr Kontext braucht):

-   Chen, J., Xiang, H., Zhao, Z., Li, L., Zhang, Y., Ding, B., Li, Q. & Xiong, S. (2024, rev. 2025). *Utilizing Precise and Complete Code Context to Guide LLM in Automatic False Positive Mitigation*. arXiv:2411.03079. https://arxiv.org/abs/2411.03079
    Nach dem Abstract führen zu breite und zu knappe Codeausschnitte LLMs bei der Bewertung von SAST-Warnungen in die Irre; präziser Kontext (LLM4FPM) verbessert die Ergebnisse. Passt zur Beobachtung, dass das Modell aus 5 Zeilen Code nicht entscheiden kann.

Nicht gefunden: eine Arbeit, die ausdrücklich ein Bedrohungsmodell als Kontext für die LLM-Triage statischer Befunde nutzt. Das könnte eine Lücke sein, die die Thesis benennen kann; vor einer solchen Aussage gezielter suchen.

### H. Benchmarks mit bekannten Sicherheitslücken (Evaluation, Ziel 4 im Exposé)

-   OWASP Foundation (Version 1.2, Musterlösung vom Juni 2016; Repository laufend gepflegt). *OWASP Benchmark for Java* (BenchmarkJava). https://github.com/OWASP-Benchmark/BenchmarkJava, Projektseite https://owasp.org/www-project-benchmark/
    Wertung laut Reiter „Scoring“ (https://owasp.org/www-project-benchmark/?tab=scoring): TPR = TP / (TP + FN), FPR = FP / (FP + TN), Score = TPR − FPR („Normalized distance from the ‘guess line’“); geprüft am 18.11.2026.
    Java-Webanwendung mit 2.740 Testfällen in 11 Kategorien mit CWE (u. a. SQL Injection, XSS, Path Traversal, Command Injection, schwache Kryptografie) und einer Musterlösung (`expectedresults-1.2.csv`): 1.415 echte Lücken, 1.325 absichtlich harmlose Fälle, die nur verwundbar aussehen. Damit lassen sich Trefferquote und Fehlalarmquote vor und nach dem LLM-Filter messen. Geprüft am 18.11.2026 über das Repository (README, Musterlösung, Lizenz GPL-2.0). Die Zahlen habe ich aus der CSV gezählt. Lokal geklont: Commit `a452b3a` vom 12.11.2026. Achtung: Er ist seit 2016 öffentlich und könnte in den Trainingsdaten der Modelle stecken (siehe `caoConcernedDataContamination2024` in `references.bib`).

-   OWASP Foundation (o. J.). *BenchmarkUtils*, Commit `4bb6db7698e4376fa028781eaf81285a81613455`. https://github.com/OWASP-Benchmark/BenchmarkUtils
    Werkzeug zur Auswertung des OWASP Benchmark mit einer Zuordnung der Befunde je Werkzeug zu den Kategorien (u. a. `SemgrepReader.translate()`, `SonarQubeReader.cweLookup()`). Danach zählt `Auswertung/owasp_benchmark.py` die Treffer. Geprüft am 19.11.2026 am Quellcode.

### I. Modelle und ihre empfohlenen Einstellungen (Modellvergleich, `benchmarkJava.qmd`)

Geprüft am 18.11.2026 auf den Seiten der Herausgeber; jeweils nur die zitierte Stelle.

-   OpenAI (o. J.). *gpt-oss*, README des Repositorys. https://github.com/openai/gpt-oss
    Empfiehlt „sampling with `temperature=1.0` and `top_p=1.0`“ und beschreibt die Denkstufen low, medium und high; Grundlage für die Einstellungen von gpt-oss im Modellvergleich.
-   OpenAI (o. J.). *gpt-oss-20b*, Modellkarte auf Hugging Face. https://huggingface.co/openai/gpt-oss-20b
    Beschreibt die Denkstufen („Low: Fast responses for general dialogue“, „Medium: Balanced speed and detail“, „High: Deep and detailed analysis“) und die Lauffähigkeit „within 16GB of memory“; Lizenz Apache 2.0.
-   Ollama (o. J.). *gpt-oss*, Seite der Ollama-Bibliothek. https://ollama.com/library/gpt-oss
    Größe 14 GB und 128K Kontext für `gpt-oss:20b`; nennt keine empfohlenen Parameter.
-   Perplexity (o. J.). *pplx-decider-flash*, Seite der Ollama-Bibliothek. https://ollama.com/library/pplx-decider-flash
    Decision Index 0.3: 58,88, mit einer Frage je Anfrage 60,05; „confidence“ zeigt, „how strongly the probabilities favor one answer“, und „isn't the chance that the answer is right“. Begründet `max_questions = 1` im Benchmark.
-   Perplexity (o. J.). *pplx-decider*, Seite der Ollama-Bibliothek. https://ollama.com/library/pplx-decider
    „a 27B decision model from Perplexity, fine-tuned from Qwen3.8-27B“, laut Perplexity „85.7% across 11 public benchmarks“ (Basismodell 74,8 %); Test E2.
-   Cloudflare (o. J.). *clef*, Seite der Ollama-Bibliothek. https://ollama.com/library/clef
    27B-Entscheidungsmodell auf Basis von Qwen3.8-27B, „tops the Decision Index, Cloudflare's leaderboard of decision models“ (ohne Zahl); widersprüchliche Angaben zur Kontextlänge (256K in der Liste, 64K in der Beschreibung); Test E3.
-   Cloudflare (o. J.). *clef-flash*, Seite der Ollama-Bibliothek. https://ollama.com/library/clef-flash
    9B-Entscheidungsmodell auf Basis von Qwen3.5-9B mit der laut Cloudflare niedrigsten Latenz (Median 38,8 ms, Clef 209,3 ms); Test E4.
-   NVIDIA (2026). *NVIDIA Nemotron 3.5 Lightning 30B A3B NVFP4*, Modellkarte auf Hugging Face, veröffentlicht am 11.08.2026. https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-NVFP4
    „Recommended sampling settings are Temperature 1.0 and Top_P 0.95“; Reasoning standardmäßig an, abschaltbar über `enable_thinking`; Lizenz OpenMDW-1.1; Test R2.
-   Ollama (o. J.). *nemotron-3.5-lightning*, Seite der Ollama-Bibliothek. https://ollama.com/library/nemotron-3.5-lightning
    „30B mixture-of-experts (MoE) model with 3B active parameters“, Tags mit 1M Kontext und ein eigener MLX-Tag (`30b-mlx`); nennt keine Sampling-Werte.
-   Qwen (o. J.). *Qwen3.8-27B*, Modellkarte auf Hugging Face. https://huggingface.co/Qwen/Qwen3.8-27B
    „Thinking Mode: temperature=1.0, top_p=0.95, top_k=20, min_p=0.0, presence_penalty=0.0, repetition_penalty=1.0“; empfohlene Ausgabelänge für das Reasoning 262.144 Tokens; Test R3.
-   Google DeepMind (o. J.). *Gemma 4 model card*. https://gemma.ai/models/gemma-4/model-card/ (Weiterleitung von https://ai.google.dev/gemma/docs/core/model_card_4)
    „Use the following standardized sampling configuration across all use cases“: temperature=1.0, top_p=0.95, top_k=64; Thinking über `<|think|>` im Systemprompt; 26B A4B mit 25,2B gesamt und 3,8B aktiven Parametern; Lizenz Apache 2.0; Test R4.
-   Ollama (o. J.). *gemma4*, Seite der Ollama-Bibliothek. https://ollama.com/library/gemma4
    Tags für 26B (davon ein eigener MLX-Tag `26b-mlx`), 256K Kontext, dieselben Sampling-Werte wie die Modellkarte.
-   Bespoke Labs (o. J.). *nimble-v3*, Seite der Ollama-Bibliothek und Liste der Tags. https://ollama.com/library/nimble-v3 (am 27.11.2026 automatisch abgerufen; Seite nicht selbst gelesen)
    9B-Entscheidungsmodell auf Basis von Qwen3.5-9B, „Decision Index 0.2.1 score of 56.88“, 32K Kontext, Lizenz CC BY-NC 4.0 („Noncommercial use only“); Test E5. Quelle des Modells laut `ollama show`: https://huggingface.co/bespokelabs/Bespoke-Nimble-9B-v3
-   Together AI (o. J.). *tev1*, Seite der Ollama-Bibliothek und Liste der Tags. https://ollama.com/library/tev1 (am 27.11.2026 automatisch abgerufen; Seite nicht selbst gelesen)
    4B-Entscheidungsmodell auf Basis von Qwen3.5-4B; widersprüchliche Angaben zum Kontext (256K in der Liste, „about 2,000 tokens“ in der Beschreibung); Angaben von Together AI ausdrücklich kein unabhängiger Benchmark; Test E6.

## Recherche vom 2026-11-26

### J. clang-tidy: Standard-Checks und Check-Gruppen (Schritt 2, `LinterKonventionen.qmd`, C und C++)

Geprüft ist jeweils nur die zitierte Stelle. Die Zahlen der Checks stammen nicht aus diesen Seiten, sondern aus `clang-tidy --list-checks` (22.1.8).

-   LLVM Project (2026). *Extra Clang Tools 22.1.0 Release Notes*. https://releases.llvm.org/22.1.0/tools/clang/tools/extra/docs/ReleaseNotes.html
    Unter „Potentially Breaking Changes“: „Removed clang-analyzer-* checks from default checks in clang-tidy.“ Belegt, dass clang-tidy ab Version 22 ohne Konfiguration keine Checks ausführt und eine eigene Auswahl nötig ist.
-   LLVM Project (o. J.). *Clang-Tidy*, Dokumentation, Quelltext `index.rst` im Zweig `release/22.x`. https://raw.githubusercontent.com/llvm/llvm-project/release/22.x/clang-tools-extra/docs/clang-tidy/index.rst
    Tabelle „There are currently the following groups of checks:“ mit der Beschreibung jeder Gruppe (z. B. `bugprone-`: „Checks that target bug-prone code constructs.“). Grundlage für die Auswahl nach Gruppen.
-   LLVM Project (o. J.). *Clang-Tidy Checks*, Quelltext `checks/list.rst` im Zweig `release/22.x`. https://raw.githubusercontent.com/llvm/llvm-project/release/22.x/clang-tools-extra/docs/clang-tidy/checks/list.rst
    Tabelle „Check aliases“: 40 der 41 `cert-`-Checks sind Aliase anderer Checks (z. B. `cert-err34-c` → `bugprone-unchecked-string-to-number-conversion`). Belegt, was `cert-*` zur Auswahl beiträgt.

### K. Linter für C#: .NET-Analyzer (Schritt 2, `LinterKonventionen.qmd`)

-   Microsoft (o. J.). *MSBuild properties for Microsoft.NET.Sdk*, Abschnitte `AnalysisMode`, `AnalysisLevel`, `EnforceCodeStyleInBuild`. https://learn.microsoft.com/en-us/dotnet/core/project-sdk/msbuild-props
    Tabelle der Modi „in increasing order of the number of rules they enable“, z. B. `Recommended`: „More aggressive mode than `Minimum` mode, where more rules are enabled as build warnings.“ Belegt, dass der Regelsatz von Microsoft stammt und nicht vom Tool.
-   Microsoft (o. J.). *C# Compiler Options to report errors and warnings*, Abschnitt `ErrorLog`. https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/compiler-options/errors-warnings
    „The ErrorLog option causes the compiler to output a Static Analysis Results Interchange Format (SARIF) log.“ Belegt, woher das Tool die Befunde der Analyzer liest.

## Recherche vom 2026-11-27

### L. LLM-Filter für SAST-Befunde, vor allem am OWASP Benchmark (Schritt 6, `benchmarkJava.qmd`)

Anlass: In den Läufen E1 bis E1-KBP filtert pplx-decider-flash keinen harmlosen Testfall. Gesucht waren Arbeiten, die dieselbe Aufgabe mit anderen Modellen oder Eingaben lösen. Die ersten vier Angaben stammen von der arXiv-Seite und dem HTML-Volltext (automatisch abgerufen am 27.11.2026). Die Volltexte habe ich nicht selbst gelesen, die Zahlen sind laut Abstract. Die letzten drei stehen im Literaturverzeichnis von `duReducingFalsePositives2026a` (S. 726–727).

-   Iranmanesh, M., Moradi Sabet, S., Marefat, S., Javidi Ghasr, A., Wilson, A., Sharafaldin, I. & Tayebi, M. A. (2025). *ZeroFalse: Improving Precision in Static Analysis with LLMs*. arXiv:2510.02534. https://arxiv.org/abs/2510.02534
    Gibt zehn LLMs die CodeQL-Meldung samt Datenflusspfad von der Quelle zum Sink und CWE-spezifische Hinweise. Laut Abstract erreichen die besten Modelle F1 0,912 auf dem OWASP Java Benchmark. Unter den Modellen ist gpt-oss-20b, das als R1 schon lokal installiert ist. Venue nicht geklärt.
-   Xiong, Y. & Zhang, T. (2026). *Sifting the Noise: A Comparative Study of LLM Agents in Vulnerability False Positive Filtering*. ISSTA 2026 (laut arXiv „to appear“). arXiv:2601.22952. https://arxiv.org/abs/2601.22952
    Vergleicht Agenten (Aider, OpenHands, SWE-agent) mit Claude Sonnet 4, DeepSeek Chat und GPT-5 auf Befunden von CodeQL, Semgrep, SonarQube und Joern am OWASP Benchmark 1.2. Laut Abstract sinkt der Anteil der Fehlalarme von über 92 % auf bis zu 6,3 %. Die Agenten dürfen das Repository durchsuchen.
-   Ameen, M. R., Alam, M. T. U. & Islam, A. (2026). *QASecClaw: A Multi-Agent LLM Approach for False Positive Reduction in Static Application Security Testing*. arXiv:2605.01885. https://arxiv.org/abs/2605.01885
    Semgrep (die Basis von OpenGrep) mit einem LLM als Filter, getestet an allen 2.740 Testfällen des OWASP Benchmark 1.2. Laut Abstract F1 90,93 % gegenüber 78,39 % für Semgrep allein. Das Modell ist gehostet (Qwen 3.5 Plus über API). Nur ein Modell, kein Venue.
-   Wagner, J., Müller, S., Näther, C., Steghöfer, J.-P. & Both, A. (2025). *Towards Effective Complementary Security Analysis using Large Language Models*. arXiv:2506.16899. https://arxiv.org/abs/2506.16899
    Filtert Befunde von SpotBugs/FindSecBugs am OWASP Benchmark mit mehreren Modellen, darunter kleinere offene (Qwen 2.5 Coder, Phi-4), mit 3-Shot-Prompting und Chain-of-Thought. Laut Abstract erkennen einige LLMs etwa 62,5 % der Fehlalarme, ohne echte Schwachstellen zu verlieren. Kein Venue.
-   Du, X., Yu, K., Wang, C., Zou, Y., Deng, W., Ou, Z., Peng, X., Zhang, L. & Lou, Y. (2025). *Minimizing False Positives in Static Bug Detection via LLM-Enhanced Path Feasibility Analysis* (LLM4PFA). arXiv:2506.10322. https://arxiv.org/abs/2506.10322
    Die Methode, die in `duReducingFalsePositives2026a` am besten abschneidet: Pfadbedingungen aus der statischen Analyse plus agentisches Schlussfolgern, ob der Sink erreichbar ist. Passt zu den harmlosen Fällen im Benchmark (Konstanten, immer wahre Bedingungen).
-   Wen, C., Cai, Y., Zhang, B., Su, J., Xu, Z., Liu, D., Qin, S., Ming, Z. & Cong, T. (2024). *Automatically Inspecting Thousands of Static Bug Warnings with Large Language Model: How Far Are We?* (LLM4SA). ACM Transactions on Knowledge Discovery from Data 18(7), Article 168. https://doi.org/10.1145/3653718
    Frühe Arbeit zur LLM-Prüfung von Warnungen statischer Analyse (C/C++, Juliet und reale Projekte) mit Codeausschnitten aus einer Abhängigkeitsanalyse. Die zweite Vergleichsmethode in `duReducingFalsePositives2026a`.
-   Wang, C., Zhang, W., Su, Z., Xu, X., Xie, X. & Zhang, X. (2024). *LLMDFA: Analyzing Dataflow in Code with Large Language Models*. NeurIPS 2024. https://arxiv.org/abs/2402.10754
    Zerlegt die Datenflussanalyse in Teilaufgaben (Quellen und Sinks finden, Datenfluss zusammenfassen, Erreichbarkeit des Pfads prüfen), um Halluzinationen zu verringern. Getestet unter anderem mit XSS und OS Command Injection aus Juliet.

## Recherche vom 2026-12-15

### M. Zahl der Befunde je Projekt (Laufzeit des Tools, `benchmarkJava.qmd`, Punkt „Typisches Projekt“)

Anlass: Der Nutzer möchte wissen, wie viele Befunde ein typisches Projekt hat, um die Laufzeit des Tools zu schätzen. Eine Studie, die SAST-Meldungen zur Sicherheit je KLOC für Java direkt angibt, habe ich nicht gefunden. Die Zahlen unten habe ich im PDF oder auf der Seite nachgelesen (abgerufen am 15.12.2026), Seitenangaben sind Seiten des PDF. Die Volltexte habe ich nicht ganz gelesen. Die Berichte der Hersteller (die letzten drei) sind Marketingmaterial mit eigener Zählweise.

-   Yerramreddy, S., Mordahl, A., Koc, U., Wei, S., Foster, J. S., Carpuat, M. & Porter, A. A. (2023). *An empirical assessment of machine learning approaches for triaging reports of static analysis tools*. Empirical Software Engineering 28, Article 28. https://doi.org/10.1007/s10664-022-10253-z
    FindSecBugs an 14 echten Java-Programmen (6.000 bis 916.000 LoC, zusammen etwa 3,6 Mio. LoC) ergab „more than 400“ Meldungen, davon 400 von Hand bewertet: 194 echt, 206 Fehlalarme (Tabelle 2, S. 9–10). Das sind etwa 29 Meldungen je Programm und 0,11 je KLOC, der nächste Vergleichswert für ein SAST-Werkzeug zur Sicherheit in Java.
-   Imtiaz, N., Murphy, B. & Williams, L. (2019). *How Do Developers Act on Static Analysis Alerts? An Empirical Study of Coverity Usage*. ISSRE 2019. https://dblp.org/rec/conf/issre/ImtiazMW19.html
    Coverity-Meldungen über mehrere Jahre in fünf Open-Source-Projekten, darunter ein Java-Projekt (Ovirt-engine, 409.018 LoC, Tabelle I, S. 4) mit 2.906 Meldungen, von denen 31,3 % behoben wurden (Tabelle IV, S. 7; über alle Projekte 27,4 bis 49,5 %). Die Zahlen sind über die ganze Geschichte gesammelt und umfassen alle Arten von Meldungen, nicht nur Sicherheit.
-   Lenarduzzi, V., Pecorelli, F., Saarimäki, N., Lujan, S. & Palomba, F. (2023). *A critical comparison on six static analysis tools: Detection, agreement, and precision*. Journal of Systems and Software 198, 111575. https://doi.org/10.1016/j.jss.2022.111575 (Preprint: arXiv:2101.08832)
    Im Preprint meldet SonarQube an 47 Java-Projekten 418.433 Warnungen, also im Mittel etwa 8.900 je Projekt; alle sechs Werkzeuge zusammen 13.554.762 (Tabelle 1, S. 16), bei einer Präzision von 18 bis 86 %. Zeigt, wie stark die Zahl ohne Einschränkung auf Sicherheit wächst. Zeitschrift und Autoren der Zeitschriftenfassung laut dblp, die Zahlen aus dem Preprint.
-   Charoenwet, W., Thongtanunam, P., Pham, V.-T. & Treude, C. (2024). *An Empirical Study of Static Analysis Tools for Secure Code Review*. ISSTA 2024. arXiv:2407.12241. https://arxiv.org/abs/2407.12241
    Fünf SAST-Werkzeuge an 815 Commits mit Schwachstellen in 92 C/C++-Projekten; laut Abstract sind mindestens 76 % der Warnungen in den verwundbaren Funktionen für die Schwachstelle irrelevant (Stichprobe von 400 aus 7.564 Warnungen, S. 9). Beleg dafür, dass ein großer Teil der Befunde Rauschen ist.
-   Snyk & The Linux Foundation (2022). *The State of Open Source Security*. Pressemitteilung vom 21.06.2022. https://www.linuxfoundation.org/press/press-release/state-of-open-source-security
    Laut Pressemitteilung hat ein durchschnittliches Projekt 49 Schwachstellen in Abhängigkeiten bei 80 direkten Abhängigkeiten, 40 % der Schwachstellen liegen in transitiven Abhängigkeiten. Grundlage: Umfrage mit über 550 Teilnehmenden und Daten von Snyk Open Source; wie gezählt wurde, steht nur im Bericht selbst (nicht gelesen).
-   Black Duck (2026). *2026 Open Source Security and Risk Analysis Report* (OSSRA). https://www.blackduck.com/resources/analyst-reports/open-source-security-risk-analysis.html
    947 kommerzielle Codebasen (November 2024 bis Oktober 2025): 87 % mit mindestens einer Schwachstelle in Open-Source-Komponenten, im Mittel 581 Schwachstellen (Median 78), davon 237 verschiedene, bei 1.180 Komponenten (Tabellen 1, 2 und 5 der Seite). Obere Abschätzung für den Teil Abhängigkeiten.
-   Veracode (2025). *2025 State of Software Security: A New View of Maturity*. https://www.veracode.com/wp-content/uploads/2025/02/State-of-Software-Security-2025.pdf
    1,8 Mio. Scans (SAST, DAST, SCA) von fast einer halben Million Anwendungen (S. 10): 80 % haben mindestens eine Sicherheitslücke (S. 11), eine typische Anwendung etwa 47 je MB (S. 22). Die Größe ist in MB angegeben, nicht in Zeilen, und lässt sich nicht direkt umrechnen.

## Lücken, die noch offen sind

-   **Bestehende Lösungen (Ziel 2):** Hier fehlen noch Quellen, die Fähigkeiten und Limitationen konkreter Produkte beschreiben (z. B. SonarQube, Semgrep, CodeQL, CodeRabbit, GitHub Copilot Code Review). Das sind meist Herstellerdokumentationen. Soll ich dazu gezielt suchen?
-   **Qualitätsmetriken jenseits von ISO 25010:** z. B. Clean Code, SQALE, Code Smells. Hier wäre ein Hinweis nötig, welche Richtung die Arbeit nehmen soll.
-   **Regelbasiertes Prompting/Regelwerke für LLMs:** Es wurde bisher nicht gezielt nach Arbeiten gesucht, die vordefinierte Regeln im Prompt verwenden.
-   Das Schwerpunktthema „sprach- und frameworkunabhängige Regeln“ ist noch nicht abgedeckt.
