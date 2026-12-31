# Fork codeministry-io/erpnext_germanized

Dieser Fork baut das Image von [encircle360-oss/erp-germany](https://github.com/encircle360-oss/erp-germany) (bis
16.61.0-28 `encircle360-oss/erpnext_germanized`) mit zusätzlichen Apps, die upstream (noch) nicht enthält. Die Datei
kennt upstream nicht; sie kollidiert deshalb bei keinem Abgleich.

> **Geschichte.** Vom 2026-11-23 bis zum 2026-11-24 brachte der Fork arm64 und die Kürzung von `node_modules`; beides hat
> upstream übernommen (#33, #39), und der Fork war ab dem 2026-11-24 archiviert. Seit dem 2026-11-25 läuft er wieder,
> diesmal für **Frappe Insights** (codeministry-io/cm-k8s-cluster, Spec 018), bis ein upstream-Release Insights enthält.
>
> **Stand 2026-11-29.** Upstream enthält Insights seit 16.61.0-7; der Betrieb läuft seither wieder auf
> `ghcr.io/encircle360-oss/erpnext_germanized` (upstream heißt seit 16.61.0-29 `erp-germany`, siehe Schritt 1 unter
> „Rückweg auf das upstream-Image“). `fork-image.yml` und `upstream-sync.yml` sind abgeschaltet (Schritt 2),
> `fork/extra-apps.json` ist leer. Archiviert wird der Fork nicht: er bleibt als Werkstatt-Repo für Beiträge an
> upstream stehen.
>
> **Seit dem 2026-11-30** gleicht `upstream-sync.yml` wieder täglich ab: neuestes upstream-Tag nach `fork`, `main` als
> Spiegel vorgespult. Ein Image entsteht dabei nicht, solange `fork-image.yml` abgeschaltet ist; der Lauf startet es
> nur, wenn es aktiv ist. Pushen darf er mit dem Secret `UPSTREAM_SYNC_TOKEN` (fine-grained PAT, Contents und
> Workflows schreiben), ohne es scheitert er, sobald upstream einen Workflow ändert.
>
> **Seit dem 2026-12-07** baut der Fork wieder ein Image für den Betrieb: das **Ist-Image** mit Bankbote und Steuerbote
> aus den Zweigen `feat/ist-versteuerung` ihrer Forks (cm-k8s-cluster Spec 033, Abschnitt „Ersetzte Apps“). Es läuft
> seit dem 2026-12-08 an erp.codeministry.io. `fork-image.yml` ist dafür wieder an. `upstream-sync.yml` war vom ersten
> Bau bis zum Rollout aus, damit der Fork auf dem Pin des Betriebs blieb, und ist seit dem 2026-12-08 wieder an (Spec
> 033, T48): jedes neue upstream-Release kommt nach `fork` und wird als `-ist1` gebaut.
>
> **Seit dem 2026-12-13** hängt der Fork wieder eine App an: **Stempelwerk** (codeministry-io/stempelwerk, eigene App
> von codeministry), zuerst am annotierten Tag `v0.2.1`, jetzt an `v0.4.2` (cm-k8s-cluster Spec 035, Abschnitt „Angehängte Apps“). Damit ist der
> Fork **dauerhaft**: der Inhaber hat am 2026-12-13 entschieden, dass er für die eigene App bleibt („Fork bleibt“).

> **Seit dem 2026-12-31** steht auf dem Testzweig `test/image-16.64.1-8` der Stand für upstream 16.64.1-8: vier ersetzte
> Apps an festen Commits. Veröffentlichen kann der Fork ihn erst, wenn die Apps annotierte Tags tragen (Abschnitt
> „Ersetzte Apps“, „Commits als Pins“).

## Warum es den Fork gibt

- **Zusätzliche Apps:** `fork/extra-apps.json` listet, was der Fork zu upstreams `apps.json` hinzufügt, heute
  `codeministry-io/stempelwerk` (Abschnitt „Angehängte Apps“). `fork-image.yml` hängt die Liste erst im Runner an, nachdem upstreams `apps.json` die eigene
  Prüfung bestanden hat. Die eingecheckte `apps.json` bleibt damit die von upstream, und der Abgleich kollidiert dort
  nie. Eine neue Version einer angehängten App kommt nur von Hand: neuer annotierter Tag, dann das Pin in
  `fork/extra-apps.json`.
- **Scanbar:** Das Image erscheint als einzelnes arm64-Manifest ohne Index und ohne Provenance-Attestation. Ein
  Schwachstellen-Scanner prüft so genau das Artefakt, das läuft.

## Wie der Fork upstream folgt

Der Default-Branch ist `fork`. `main` bleibt ein unveränderter Spiegel von upstream.

| Workflow | Wann | Was |
|---|---|---|
| `upstream-sync.yml` | täglich 05:23 UTC und auf Knopfdruck | merged das neueste upstream-Tag **direkt** nach `fork`, ohne Pull Request, spult `main` vor und startet `fork-image.yml`, sofern aktiv |
| `fork-image.yml` | nach jedem Abgleich, bei jedem Push auf `fork` und montags | baut mit den zusätzlichen und den ersetzten Apps, führt den Site-Test aus, vergleicht ein Image mit ersetzten oder angehängten Apps mit dem upstream-Image und veröffentlicht nur danach `ghcr.io/codeministry-io/erpnext_germanized:<version>-cm<n>`, mit ersetzten Apps `<version>-ist<n>`; nur ein Lauf auf `fork` veröffentlicht |

- **Version und Revision:** `<version>` ist das upstream-Tag aus `fork/upstream-tag` ohne `v`, etwa `16.61.0-6`.
  `n` zählt die Builds dieser Version: 1 nach dem Abgleich, jede Woche eins mehr für den Neubau desselben Stands.
  Der Betrieb (cm-k8s-cluster) folgt diesen Tags per Renovate.
- **Spur im Repository:** Zu jedem veröffentlichten Image gehört ein annotierter Git-Tag `cm/<version>-cm<n>`, dessen
  Nachricht den Lauf nennt. Ein Build, dessen Site-Test oder Vergleich scheitert, veröffentlicht weder Image noch
  Git-Tag.
- **Konflikte:** `CHANGELOG.md`, `README.md`, `apps.json` und `docs/apps.md` übernimmt der Abgleich immer in der Fassung von upstream. Jede andere
  Datei mit Konflikt lässt den Lauf scheitern und öffnet ein Issue mit Tag und Dateiliste; gepusht wird dann nichts.
  Gelöst wird von Hand, mit dem Tag aus dem Issue:

  ```bash
  git fetch upstream --tags
  git switch fork && git pull
  git merge --no-ff <tag>                       # Konflikte lösen
  git checkout <tag> -- CHANGELOG.md README.md apps.json docs/apps.md
  echo <tag> > fork/upstream-tag
  git commit -am "merge upstream <tag>"
  git push origin fork
  gh workflow run fork-image.yml --ref fork
  ```

- **Nur über den Sync-Workflow:** Den Knopf „Sync fork“ auf GitHub nicht benutzen. Er merged `main` von upstream,
  ohne `fork/upstream-tag` nachzuziehen, und das Image trüge dann eine Version, die sein Code nicht ist.
  `fork-image.yml` bricht deshalb ab, wenn das oberste Release in `CHANGELOG.md` nicht dem Tag in
  `fork/upstream-tag` entspricht.
- **Abgeschaltet:** Die Workflows von upstream mit Zeitplan (`versions.yml`, `security.yml`) laufen im Fork nicht.
- **Branch `insights-probe`:** die Testimages `-insights-probe.<n>` vom 2026-11-25 und die Vorlage für den späteren
  Upstream-PR mit Insights. Der Betrieb nutzt ihn nicht mehr.

## Ersetzte Apps (Ist-Versteuerung, cm-k8s-cluster Spec 033; Lieferaktion, Spec 037)

Der Betrieb braucht Beiträge an vier Apps, bevor ein upstream-Release sie trägt: die Ist-Versteuerung in Bankbote und
Steuerbote, die Beiträge an Automatisierungsbote und den Versand per HTTP in Versandbote. Der Fork ersetzt diese vier
Apps von upstreams `apps.json` und lässt alle anderen, wie upstream sie baut. Bankbote und Steuerbote teilen eine
Zahlung über `erp_germany.vat_share` auf; dieses Modul liegt im Fork selbst, bis upstream es trägt.

- **Pins:** `fork/app-overrides.json` nennt je App, was sie ersetzt (`replaces`, die URL bei encircle360-oss), die URL
  des Forks, `version` (`__version__` der App an diesem Stand) und entweder `branch`, einen annotierten Tag der Form
  `v<release>-ist.<n>` auf dem Release, auf dem der Zweig aufsetzt, oder `commit`, den vollen SHA. Ein Tag wird nie
  verschoben; ein neuer Stand ist ein neuer Tag `-ist.<n+1>` und ein PR auf diese Datei. Ein Zweigname ist kein Pin, und
  ein Zweig mit dem Namen des Tags hält den Lauf an (`bench get-app --branch` nähme ihn statt des Tags).
- **Commits als Pins:** nur abseits des Zweigs `fork`, also für einen Lauf, der nichts veröffentlicht. bench klont mit
  `git clone --branch`, das keinen Commit nimmt; der Runner holt den Commit deshalb nach `fork-pins/<app>.git`, gibt ihm
  dort einen Tag mit dem SHA als Namen, und `fork/containerfile.patch` lässt den Bau von dort klonen. Auf `fork` endet
  der Lauf mit einem Commit-Pin vor dem Bau: erst die Tags setzen, dann `commit` durch `branch` ersetzen.
- **Image für eine lokale Probe:** `gh workflow run fork-image.yml --ref <Testzweig> -f keep-image=true` legt das geprüfte
  Image drei Tage als Artefakt `tested-image` am Lauf ab (öffentlich ladbar), auf `fork` nie. Lokal: `gh run download`,
  Prüfsumme vergleichen, `zstd -dc image.tar.zst | docker load`.
- **Suffix:** `fork/image-suffix` sagt `ist`. Ersetzt die Datei Apps, muss das Suffix `ist` sein und umgekehrt, sonst
  baut der Lauf nicht. Das Image trägt URL, Tag, Commit und Version je App im Label `io.codeministry.erpnext.app-pins`,
  weil `bench version` keinen Commit zeigt.
- **Nur im Runner:** Wie `fork/extra-apps.json` wirken die Ersetzungen, `fork/site-test.patch` (der Site-Test sucht den
  Pin unter der URL des Forks und erwartet `version`) und `fork/containerfile.patch` (bindet `fork-constraints.txt` und
  `fork-pins` in `bench init` und `bench get-app` ein) nur in der Kopie des Runners, nach upstreams eigener Prüfung.
  Passt ein Patch nach einem upstream-Release nicht mehr, endet der Lauf vor dem Bau; dann den Patch gegen die neue
  Fassung erneuern.
- **Ist-Versteuerung im Site-Test:** Nach upstreams Site-Test legt `fork/site-test-ist.sh` eine zweite frische Site mit
  jeder App des Images an, lässt `bench migrate` laufen und rechnet mit `fork/site_test_ist.py` ein Unternehmen nach
  vereinnahmten Entgelten durch: Besteuerung am Unternehmen, Teilzahlungen über Bankbote, Voranmeldungen in Steuerbote.
  Danach laufen die Ist-Testmodule der beiden Apps auf einer dritten frischen Site ohne
  Automatisierungsbote, dessen Vorschläge je Bankzeile zwei Abfragen kosten und den Test der Abfragezahl von Bankbote
  verfälschen. Ein fehlendes, leeres oder unerwartet übersprungenes Modul ist ein Fehler.
- **Python-Pakete wie upstream:** Der Planungsschritt erzeugt `fork-constraints.txt` in jedem Lauf aus `pip freeze` des
  upstream-Images derselben Version (Eingabe `reference-image`, sonst aus `fork/upstream-tag` mit dem arm64-Digest).
  Verlangt eine ersetzte App ein Paket, das dieses Image nicht oder anders trägt, endet der Lauf vor dem Bau mit
  `pin <app> needs <paket> <bedingung>, <image> carries <version>`.
- **Sperre:** Pinnt upstream eine ersetzte App auf einem neueren Release als dem, auf dem ihr Tag aufsetzt, endet der
  Lauf vor jeder Tag-Prüfung mit `pin <app> <tag> is behind upstream <tag>` und öffnet ein Issue: dann den Zweig im Fork
  der App auf das neue Release heben und einen neuen Tag setzen.
- **Vergleich vor dem Push:** Nach dem Site-Test vergleicht `fork/image-checks.sh compare` das Image mit dem
  upstream-Image derselben Version: dieselbe upstream-Version (Label `org.opencontainers.image.version`), `bench
  version` und `sites/apps.txt` gleich ausser den ersetzten Apps, `pip freeze` gleich ausserhalb ihrer Einträge, das
  Feld jeder ersetzten App da (`FIELDS`, nur für die ersetzten) und `erp_germany.vat_share` importierbar, sobald Bankbote
  oder Steuerbote ersetzt ist. Nur bankbote, steuerbote, automatisierungsbote und versandbote dürfen ersetzt sein
  (`ALLOWED`). Jede Abweichung endet mit
  `compare <image> against <reference>: <abweichung>`, ohne Image und ohne Git-Tag. Der Planungsschritt führt vorher
  `fork/image-checks.sh selftest` aus, der jede dieser Abweichungen an Fixtures rot belegt.
- **Kein Überschreiben:** Steht der geplante Tag schon in der Registry (ein früherer Lauf pushte, aber setzte keinen
  Git-Tag), endet der Lauf; antwortet die Registry oder ein Fork nicht, ebenfalls. Nur ein Lauf auf `fork` pusht und
  setzt den Git-Tag `cm/<tag>`; ein Lauf auf einem Testzweig baut und prüft nur.
- **Abgleich:** `upstream-sync.yml` war vom ersten Bau des Ist-Images bis zum Rollout aus und ist seit dem 2026-12-08
  wieder an (Spec 033, T48). Ein neues upstream-Release kommt damit täglich nach `fork`, der Lauf startet
  `fork-image.yml`, das neue `-ist`-Image besteht den Vergleich vor dem Push oder geht nicht hinaus, und der Betrieb
  nimmt es per Renovate. Hält der Betrieb die Basis an, wird der Workflow wieder abgeschaltet.
- **Erkennung:** Der Job „Check whether the fork can go“ schreibt je ersetzter App, ob upstreams neuestes Release sie auf
  einem Tag pinnt, dessen DocType das Feld ihres Beitrags trägt (`vat_transfer_accounts` bei Bankbote, `receipts` an
  der Voranmeldung bei Steuerbote, `printed_names` bei Automatisierungsbote, `secret_address` am Versandziel bei
  Versandbote): `Ausstieg Ist: <app> <tag> in upstream <release>: <feld> erfuellt|offen`
  (`fork/image-checks.sh exit-status`). Eine unlesbare Datei endet mit einem Fehler. Die Probe
  `erpnext-ist-image.sh upstream` in cm-k8s-cluster muss dieselben Felder lesen.
- **Wann sie entfallen:** eine einzelne App, wenn ihre Zeile `erfuellt` ist (ihren Eintrag aus
  `fork/app-overrides.json` nehmen); alle, wenn alle `erfuellt` sind. Dann wechselt der Betrieb nach einem lokalen
  Beleg auf das upstream-Image, und hier werden `fork/app-overrides.json` geleert, `fork/image-suffix`,
  `fork/site-test.patch` und `fork/containerfile.patch` entfernt.
- **Rückweg im Betrieb:** auf das upstream-Image derselben oder einer neueren Version per Revert-PR in cm-k8s-cluster,
  Sicherung davor (`apps/services/erpnext/README.md` § Ist-Image dort). Die Tabellen der Ist-Versteuerung bleiben dabei in
  der Datenbank, ihre DocTypes und Felder entfernt `bench migrate`; ein zweiter Hinweg stellt sie wieder her.

### Automatisierungsbote und Versandbote (cm-k8s-cluster Spec 037)

Bis Automatisierungsbote 0.11.4 trug der Fork-Stand die Lieferaktion mit dem eigenen DocType Automation Delivery Target.
Seit 0.12.0 gibt es ihn dort nicht mehr: Den Versand an ein Ziel per HTTP trägt der Zweig `feat/http-channel` von
Versandbote, Automatisierungsbote behält seine übrigen Beiträge. Trug die Site die Lieferaktion, setzt `bench migrate` die
freigegebenen Regeln mit ihren Aktionen aus und schreibt in die Ausgabe und das Fehlerprotokoll, was bleibt: Gesendet
wird danach nichts mehr, bis Versandziele und Regeln in Versandbote stehen. Die alten Lieferziele also vor dem Wechsel
notieren. Der Site-Test prüft diesen Übergang nicht, denn er beginnt mit einer frischen Site.

## Angehängte Apps (Stempelwerk, cm-k8s-cluster Spec 035)

Der Betrieb braucht **Stempelwerk** im Image: die eigene Frappe-App von codeministry, die beendete, abrechenbare
Kimai-Einträge als Zeiterfassung nach ERPNext holt. Upstream führt sie nicht, und sie soll dort nicht hin: sie ist ein
eigenes Werkzeug. Der Fork hängt sie deshalb an upstreams Apps an und lässt alles andere, wie upstream es baut.

- **Pin:** `fork/extra-apps.json` nennt je App die URL und einen annotierten Release-Tag (`branch`, Form
  `v<major>.<minor>.<patch>`), heute `https://github.com/codeministry-io/stempelwerk` an `v0.4.2`. Hier ist ein Zweigname, ein Commit oder ein leichter Tag kein Pin: der Planungsschritt liest den Tag mit `git
  ls-remote <url> refs/tags/<tag>^{}` und endet ohne zweite Zeile (`extra <app> <tag> is no annotated tag`), ein Zweig
  mit dem Namen des Tags hält den Lauf an (`fork/image-checks.sh no-branch`). Der leichte Tag `v0.2.0` von Stempelwerk
  wird nie verschoben und nie gepinnt. Ein neuer Stand der App ist ein neuer annotierter Tag und ein PR auf diese
  Datei. Eine App, die upstreams `apps.json` schon führt, darf hier nicht stehen (der Lauf endet).
- **Label:** Der Planungsschritt liest Commit und `__version__` (`<app>/__init__.py`) am Tag und gibt sie dem Image
  im eigenen Label `io.codeministry.erpnext.extra-apps` mit (`app`, `url`, `tag`, `commit`, `version`), weil
  `bench version` keinen Commit zeigt. `io.codeministry.erpnext.app-pins` nennt weiter nur die ersetzten Apps.
- **Python-Pakete wie upstream:** Stempelwerk bringt keine eigene Abhängigkeit mit (`dependencies = []`). Der Checkout
  am Tag geht neben die ersetzten Apps, die Vorprüfung gegen `fork-constraints.txt` deckt ihn mit ab; eine App, die
  ein Paket verlangt, das das upstream-Image nicht oder anders trägt, endet dort vor dem Bau.
- **Site-Test:** upstreams `tests/site/run.sh` liest die erweiterte `apps.json` des Runners, findet die App aus
  ihrem Tag gebaut und installiert sie auf einer frischen Site. Ein eigener Patch dafür ist nicht nötig.
- **Vergleich vor dem Push:** Der Schritt Compare läuft, wenn Apps ersetzt **oder** angehängt sind (ein Fall von
  `fork/image-checks.sh selftest` liest diese Bedingung), und bekommt das JSON des Labels `extra-apps` als fünftes
  Argument. Die angehängten Apps dürfen zusätzlich in `sites/apps.txt` (genau einmal), in `bench version` (genau mit
  ihrem `__version__`) und mit ihrer Editable-Zeile in `pip freeze` stehen. Fehlt eine, trägt sie eine andere
  Version, steht eine weitere nicht genannte App oder ein anderes Paket im Image, ist eine angehängte App zugleich
  ersetzt oder schon im upstream-Image, endet der Lauf ohne Image und ohne Git-Tag. `selftest` belegt jeden Fall an
  einer Fixture rot und das Image mit genau den genannten Apps grün, auch ein Image nur mit angehängten Apps.
- **Endung:** Sie bleibt `ist`, solange `fork/app-overrides.json` Apps ersetzt. Ein Image nur mit angehängten Apps
  hieße `cm<n>` und wird ebenso verglichen.
- **Im Betrieb zwei Schritte:** Das Image trägt die App, die Site bekommt sie erst, wenn cm-k8s-cluster sie in
  `installApps` und `APPS` setzt (Spec 035, PR B). Kimai erreicht die App über `time.codeministry.io` in
  `egressProxy.allowedHosts` des Egress-Proxys von cm-k8s-cluster. Das Kimai-Token liegt nie im Image oder im Cluster,
  nur im Passwortfeld der Site.
- **Rückweg:** in dieser Reihenfolge: Sicherung der Site, PR in cm-k8s-cluster ohne `stempelwerk` in `installApps`
  und `APPS`, auf das Wort des Inhabers `bash scripts/apps/erpnext-setup.sh uninstall-stempelwerk`, und nur danach,
  optional, das Image: hier `fork/extra-apps.json` wieder `[]`, das nächste `-ist<n+1>` auf der dann geltenden Basis
  kommt per Renovate-PR. Das Image geht nur vorwärts, nie zurück auf ein älteres Tag; ein Image, das die deinstallierte
  App noch trägt, ist der getragene Zwischenstand. Der erweiterte Vergleich bleibt, ohne angehängte App wirkt er wie
  vorher.

## Wann der Fork entfallen kann

Wenn das neueste upstream-Release jede App aus `fork/extra-apps.json` in seiner `apps.json` führt und die ersetzten
Apps mit ihren Beiträgen trägt (Abschnitt „Ersetzte Apps“).

**Dieses Kriterium greift seit dem 2026-12-13 nicht mehr:** `fork/extra-apps.json` führt mit Stempelwerk eine eigene
App von codeministry, die upstream nicht führt und nicht führen soll. Der Inhaber hat am 2026-12-13 entschieden, dass
der Fork dafür auf Dauer bleibt (cm-k8s-cluster Spec 035, Antwort auf die offene Frage 2: „Fork bleibt“). Der Job
meldet für Stempelwerk deshalb dauerhaft „offen“; das ist erwartet. Ein Angebot der App an upstream bleibt später
möglich; erst wenn upstream sie führt, gilt das Kriterium wieder. Der Job „Check whether the fork can go“ in
`upstream-sync.yml` prüft beides bei jedem Lauf und schreibt je App „erfüllt“ bzw. „erfuellt“ oder „offen“ in seine
Zusammenfassung.

## Rückweg auf das upstream-Image

1. Das Image im Betrieb auf `ghcr.io/encircle360-oss/erp-germany:<version>` umstellen (arm64-Plattform-Digest). Upstream
   hat sich mit 16.61.0-29 umbenannt: ab 16.61.0-29 gibt es das Image nur unter `erp-germany`, bis einschließlich
   16.61.0-28 (die Basis von `16.61.0-28-ist1`) nur unter `ghcr.io/encircle360-oss/erpnext_germanized`. Dieses Paket
   bleibt bestehen, bekommt aber keine Tags mehr; sein `latest` steht auf 16.61.0-28.
2. `upstream-sync.yml` und `fork-image.yml` abschalten (`gh workflow disable`).
3. Den Fork archivieren. Die veröffentlichten Images bleiben in der Registry stehen.
