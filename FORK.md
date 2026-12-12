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

## Warum es den Fork gibt

- **Zusätzliche Apps:** `fork/extra-apps.json` listet, was der Fork zu upstreams `apps.json` hinzufügt, heute
  `frappe/insights`. `fork-image.yml` hängt die Liste erst im Runner an, nachdem upstreams `apps.json` die eigene
  Prüfung bestanden hat. Die eingecheckte `apps.json` bleibt damit die von upstream, und der Abgleich kollidiert dort
  nie. Die Insights-Version zieht niemand automatisch nach; gehoben wird sie in `fork/extra-apps.json` von Hand.
- **Scanbar:** Das Image erscheint als einzelnes arm64-Manifest ohne Index und ohne Provenance-Attestation. Ein
  Schwachstellen-Scanner prüft so genau das Artefakt, das läuft.

## Wie der Fork upstream folgt

Der Default-Branch ist `fork`. `main` bleibt ein unveränderter Spiegel von upstream.

| Workflow | Wann | Was |
|---|---|---|
| `upstream-sync.yml` | täglich 05:23 UTC und auf Knopfdruck | merged das neueste upstream-Tag **direkt** nach `fork`, ohne Pull Request, spult `main` vor und startet `fork-image.yml`, sofern aktiv |
| `fork-image.yml` | nach jedem Abgleich, bei jedem Push auf `fork` und montags | baut mit den zusätzlichen und den ersetzten Apps, führt den Site-Test aus, vergleicht ein Image mit ersetzten Apps mit dem upstream-Image und veröffentlicht nur danach `ghcr.io/codeministry-io/erpnext_germanized:<version>-cm<n>`, mit ersetzten Apps `<version>-ist<n>`; nur ein Lauf auf `fork` veröffentlicht |

- **Version und Revision:** `<version>` ist das upstream-Tag aus `fork/upstream-tag` ohne `v`, etwa `16.61.0-6`.
  `n` zählt die Builds dieser Version: 1 nach dem Abgleich, jede Woche eins mehr für den Neubau desselben Stands.
  Der Betrieb (cm-k8s-cluster) folgt diesen Tags per Renovate.
- **Spur im Repository:** Zu jedem veröffentlichten Image gehört ein annotierter Git-Tag `cm/<version>-cm<n>`, dessen
  Nachricht den Lauf nennt. Ein Build, dessen Site-Test scheitert, veröffentlicht weder Image noch Git-Tag.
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

## Ersetzte Apps (Ist-Versteuerung, cm-k8s-cluster Spec 033)

Der Betrieb braucht Bankbote und Steuerbote mit der Ist-Versteuerung, bevor ein upstream-Release sie trägt. Der Fork
ersetzt deshalb diese zwei Apps von upstreams `apps.json` und lässt alles andere, wie upstream es baut.

- **Pins:** `fork/app-overrides.json` nennt je App, was sie ersetzt (`replaces`, die URL bei encircle360-oss), die URL
  des Forks, einen annotierten Tag dort (`branch`, Form `v<release>-ist.<n>` auf dem Release, auf dem der Zweig
  aufsetzt) und `version` (`__version__` der App an diesem Tag). Heute `codeministry-io/bankbote` `v0.14.1-ist.2` und
  `codeministry-io/steuerbote` `v0.16.1-ist.2`. Ein Tag wird nie verschoben; ein neuer Stand ist ein neuer Tag
  `-ist.<n+1>` und ein PR auf diese Datei. Ein Zweigname oder ein Commit ist kein Pin, und ein Zweig mit dem Namen des
  Tags hält den Lauf an (`bench get-app --branch` nähme ihn statt des Tags). Die Datei ist ein JSON-Array.
- **Suffix:** `fork/image-suffix` sagt `ist`. Ersetzt die Datei Apps, muss das Suffix `ist` sein und umgekehrt, sonst
  baut der Lauf nicht. Das Image trägt URL, Tag, Commit und Version je App im Label `io.codeministry.erpnext.app-pins`,
  weil `bench version` keinen Commit zeigt.
- **Nur im Runner:** Wie `fork/extra-apps.json` wirken die Ersetzungen, `fork/site-test.patch` (der Site-Test sucht den
  Pin unter der URL des Forks und erwartet `version`) und `fork/containerfile.patch` (bindet `fork-constraints.txt` in
  `bench init` und `bench get-app` ein) nur in der Kopie des Runners, nach upstreams eigener Prüfung. Passt ein Patch
  nach einem upstream-Release nicht mehr, endet der Lauf vor dem Bau; dann den Patch gegen die neue Fassung erneuern.
- **Python-Pakete wie upstream:** Der Planungsschritt erzeugt `fork-constraints.txt` in jedem Lauf aus `pip freeze` des
  upstream-Images derselben Version (Eingabe `reference-image`, sonst aus `fork/upstream-tag` mit dem arm64-Digest).
  Verlangt eine ersetzte App ein Paket, das dieses Image nicht oder anders trägt, endet der Lauf vor dem Bau mit
  `pin <app> needs <paket> <bedingung>, <image> carries <version>`.
- **Sperre:** Pinnt upstream eine ersetzte App auf einem neueren Release als dem, auf dem ihr Tag aufsetzt, endet der
  Lauf vor jeder Tag-Prüfung mit `pin <app> <tag> is behind upstream <tag>` und öffnet ein Issue: dann den Zweig im Fork
  der App auf das neue Release heben und einen neuen Tag setzen.
- **Vergleich vor dem Push:** Nach dem Site-Test vergleicht `fork/image-checks.sh compare` das Image mit dem
  upstream-Image derselben Version: dieselbe upstream-Version (Label `org.opencontainers.image.version`), `bench
  version` und `sites/apps.txt` gleich ausser bankbote und steuerbote, `pip freeze` gleich ausserhalb ihrer Einträge,
  beide Felder der Ist-Versteuerung da. Nur bankbote und steuerbote dürfen ersetzt sein. Jede Abweichung endet mit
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
  einem Tag pinnt, dessen DocType das Feld der Ist-Versteuerung trägt (`vat_transfer_accounts` bei Bankbote,
  `taxation_years` bei Steuerbote): `Ausstieg Ist: <app> <tag> in upstream <release>: <feld> erfuellt|offen`
  (`fork/image-checks.sh exit-status`). Die Probe `erpnext-ist-image.sh upstream` in cm-k8s-cluster liest dasselbe.
- **Wann sie entfallen:** wenn beide `erfuellt` sind. Dann wechselt der Betrieb nach einem lokalen Beleg auf das
  upstream-Image, und hier werden `fork/app-overrides.json` geleert, `fork/image-suffix`, `fork/site-test.patch` und
  `fork/containerfile.patch` entfernt.
- **Rückweg im Betrieb:** auf das upstream-Image derselben oder einer neueren Version per Revert-PR in cm-k8s-cluster,
  Sicherung davor (`apps/services/erpnext/README.md` § Ist-Image dort). Die Tabellen der Ist-Versteuerung bleiben dabei in
  der Datenbank, ihre DocTypes und Felder entfernt `bench migrate`; ein zweiter Hinweg stellt sie wieder her.

## Wann der Fork entfallen kann

Wenn das neueste upstream-Release jede App aus `fork/extra-apps.json` in seiner `apps.json` führt und beide ersetzten
Apps mit ihren Beiträgen trägt (Abschnitt „Ersetzte Apps“). Der Job „Check whether the fork can go“ in
`upstream-sync.yml` prüft beides bei jedem Lauf und schreibt je App „erfüllt“ bzw. „erfuellt“ oder „offen“ in seine
Zusammenfassung.

## Rückweg auf das upstream-Image

1. Das Image im Betrieb auf `ghcr.io/encircle360-oss/erp-germany:<version>` umstellen (arm64-Plattform-Digest). Upstream
   hat sich mit 16.61.0-29 umbenannt: ab 16.61.0-29 gibt es das Image nur unter `erp-germany`, bis einschließlich
   16.61.0-28 (die Basis von `16.61.0-28-ist1`) nur unter `ghcr.io/encircle360-oss/erpnext_germanized`. Dieses Paket
   bleibt bestehen, bekommt aber keine Tags mehr; sein `latest` steht auf 16.61.0-28.
2. `upstream-sync.yml` und `fork-image.yml` abschalten (`gh workflow disable`).
3. Den Fork archivieren. Die veröffentlichten Images bleiben in der Registry stehen.
