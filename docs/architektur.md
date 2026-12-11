# Architektur

ERP-Germany ist ein Rezept für ein Image. Das Rezept besteht aus `apps.json` mit den Apps und ihren Tags, dem `Containerfile` aus frappe_docker und `build.sh` für den lokalen Build. Ins Image kommen aus diesem Repository zwei Dinge: ein Startskript, `image/erp-germany-entrypoint.sh`, das den Flow-Server von Frappe neben dem Webserver betreibt, und die kleine App `erp_germany` aus dem Ordner `erp_germany/`, die in ERPNext zeigt, dass die Site mit ERP-Germany läuft, siehe [Die App erp_germany](#die-app-erp_germany); alles andere sind Frappe, die Apps aus `apps.json` und ihre Laufzeit. Diese Seite beschreibt, wie das Image entsteht und was darin steckt. Den Betrieb beschreibt [Betrieb](betrieb.md), Werkzeuge und CI [Entwicklung](entwicklung.md).

## Das Rezept und sein Ursprung

Das `Containerfile` ist `images/custom/Containerfile` aus [frappe_docker](https://github.com/frappe/frappe_docker) v4.2.0, das Rezept, das frappe_docker für Images mit eigenen Apps vorsieht. Es steht wie das Original unter der MIT-Lizenz, ihr Text liegt in `LICENSES/frappe_docker.MIT.txt`. Gegenüber dem Original ändert sich nur:

- **Ghostscript** wird in der Stufe `base` installiert, siehe [Ghostscript](#ghostscript).
- **Die Vorgaben der ARGs sind die Pins:** `FRAPPE_BRANCH` nennt statt des Branches `version-16` ein Release-Tag von Frappe; welches, zeigt die Tabelle im [README](../README.md#enthaltene-apps). Dazu kommen `FRAPPE_PATH=https://github.com/frappe/frappe`, `PYTHON_VERSION=3.14`, `DEBIAN_BASE=trixie`, `NODE_VERSION=24`, `WKHTMLTOPDF_VERSION=0.12.6.1-3` und `WKHTMLTOPDF_DISTRO=bookworm`. `INSTALL_CHROMIUM` bleibt wie im Original auf `true`.
- **Das erste `FROM` nennt das Basis-Image wörtlich und pinnt es per Digest**, `python:3.14-slim-trixie@sha256:…`, damit Dependabot es aktualisieren kann: Der Digest ändert sich mit jedem neuen Build des Tags, etwa mit einer neuen Patch-Version von Python oder Korrekturen aus Debian. Tests in `tests/` prüfen, dass der Digest dasteht und dass das Image zu `PYTHON_VERSION` und `DEBIAN_BASE` passt.
- **Das Paket von wkhtmltopdf wird geprüft.** Nach dem Laden vergleicht der Build seine SHA-256-Summe mit `WKHTMLTOPDF_SHA256_AMD64` oder `WKHTMLTOPDF_SHA256_ARM64`, je nach Plattform, und bricht ab, wenn sie nicht passt. Das Release von wkhtmltopdf veröffentlicht keine Summen; die Vorgaben stammen aus den geladenen Paketen und ändern sich mit `WKHTMLTOPDF_VERSION` und `WKHTMLTOPDF_DISTRO`.
- **OCI-Labels** beschreiben das Image, siehe [Labels](#labels).
- **`apps.json` kommt geteilt in den Build statt als Secret:** Die Stufe `app-lists` teilt es in `core.json` und `own.json`, `builder` installiert mit `bench init` alle Apps außer den eigenen Apps aus `OWN_APPS`, und die Stufe `own` fügt diese mit `bench get-app` und `bench build --apps` hinzu. `CACHE_BUST` entfällt, siehe [apps.json im Build](#appsjson-im-build).
- **Die Apps werden unter den Anforderungen von Frappe installiert:** `builder` schreibt vor `bench init` die Abhängigkeiten aus der `pyproject.toml` von Frappe als Constraints und nennt sie in `UV_CONSTRAINT`, siehe [apps.json im Build](#appsjson-im-build).
- **Die Bench kommt in Schichten nach der Häufigkeit ihrer Änderungen ins Image:** die Bench ohne die eigenen Apps aus der Stufe `core` in einer Schicht, was die eigenen Apps hinzufügen, aus der Stufe `own` in einer kleinen Schicht danach. Die Anweisungen der Stufe `backend`, die mit den Apps nichts zu tun haben, stehen deshalb vor der Bench, siehe [Schichten des Images](#schichten-des-images).
- **Die Updates von Debian kommen als eigene Schicht:** Die Stufe `debian-updates` listet sie, `backend` installiert sie. Statt `base` läuft bei jeder Veröffentlichung nur diese Stufe ohne Cache.
- **Eigene `RUN` in den Stufen `core` und `own` entfernen die Node.js-Pakete, die nach dem Build niemand lädt**, siehe [Node.js-Pakete nach dem Build](#nodejs-pakete-nach-dem-build). Dieselben `RUN` verschieben die Assets nach `/home/frappe/frappe-bench/assets` und legen das Verzeichnis `flow-server` an; im Original geschieht das Verschieben in `backend`.
- **Die App `erp_germany` aus dem Build-Kontext:** Ein eigenes `RUN` der Stufe `own` installiert sie aus dem Ordner `erp_germany/` nach den eigenen Apps, und `backend` setzt `ERP_GERMANY_VERSION` auf die Version des Labels, siehe [Die App erp_germany](#die-app-erp_germany).
- **Ein eigenes Startskript nach dem Entrypoint von frappe_docker:** `ENTRYPOINT` ruft `entrypoint.sh` von frappe_docker mit `/usr/local/bin/erp-germany-entrypoint.sh` aus `image/` auf. `entrypoint.sh` verlinkt die Assets und führt das Skript mit dem Befehl des Containers aus. Für den Webserver betreibt es daneben den Flow-Server, jeden anderen Befehl führt es unverändert mit `exec` aus, siehe [Flow-Server](betrieb.md#flow-server). Die Stufen `core` und `own` legen dafür das Verzeichnis `flow-server` der Bench an, in dem der Socket des Flow-Servers liegt.

Die Startskripte und die nginx-Vorlage, die das Original aus seinem Verzeichnis `resources/core` kopiert, kommen unverändert aus derselben Version von frappe_docker. Das `Containerfile` lädt sie beim Build und prüft dabei ihre SHA-256-Summe. Der Kopf des `Containerfile` nennt jede Abweichung vom Original, damit sich die nächste Version von frappe_docker Zeile für Zeile vergleichen lässt. Tests in `tests/` prüfen, dass alle Dateien von frappe_docker aus einem Release mit Prüfsumme kommen, dass `ENTRYPOINT` zuerst `entrypoint.sh` von frappe_docker und dann das Skript dieses Repositories nennt und dass der Kopf und die Pfade des Workflows Image jede Datei nennen, die das Image aus diesem Repository übernimmt.

## Stufen des Containerfile

| Stufe | Was sie tut |
|---|---|
| `base` | Debian trixie mit Python 3.14 aus `python:3.14-slim-trixie`. Legt den Benutzer `frappe` an (UID 1000, Gruppe 0) und installiert nginx, git, die Clients von MariaDB und PostgreSQL, restic und gpg für Sicherungen, wait-for-it und jq, die Bibliotheken für WeasyPrint, Ghostscript, wkhtmltopdf mit gepatchtem Qt und Chromium als `chromium-headless-shell`. Node.js 24 kommt über nvm mit yarn und pnpm, bench über pip. nginx läuft ohne root, die Verzeichnisse gehören der Gruppe 0, damit das Image auch mit beliebiger UID läuft, etwa unter OpenShift. |
| `debian-updates` | Listet die Debian-Pakete, für die es seit dem Build von `base` Updates gibt, als `name=version` in `/debian-updates`; ohne Updates bleibt die Liste leer. Läuft bei jeder Veröffentlichung ohne Cache. |
| `app-lists` | Teilt `apps.json` mit `python -m erp_germany_tools split-apps` in `core.json` und `own.json`. |
| `builder` | Installiert Compiler und Entwicklungsbibliotheken, die Python-Pakete der Apps zum Bauen brauchen. Schreibt die Abhängigkeiten von Frappe zum Tag `FRAPPE_BRANCH` als Constraints für uv. Führt `bench init` mit Frappe aus `FRAPPE_PATH` zum Tag `FRAPPE_BRANCH` und den Apps aus `core.json` aus und entfernt danach die `.git`-Verzeichnisse der Apps. |
| `core` | Die Bench aus `builder`, wie das Image sie übernimmt: ohne die Node.js-Pakete, die nur zum Bauen da waren, mit den gebauten Assets unter `/home/frappe/frappe-bench/assets` statt unter `sites/assets`, damit sie zum Image gehören und nicht zum Volume `sites`, und mit dem Verzeichnis `flow-server`. |
| `own` | Fügt der Bench aus `builder` die Apps aus `own.json` und danach die App `erp_germany` aus dem Build-Kontext hinzu, baut ihre Assets, kürzt und verschiebt wie `core` und legt mit `python -m erp_germany_tools bench-delta` unter `/home/frappe/own` ab, was diese Bench gegenüber der aus `core` hinzufügt, ändert oder entfernt. |
| `backend` | Das Image, das veröffentlicht wird. Installiert die Updates aus `debian-updates`, legt die Startskripte ab, kopiert die Bench aus `core` nach `/home/frappe/frappe-bench`, ohne Compiler und Entwicklungsbibliotheken, und darüber den Unterschied aus `own`. Setzt Volumes, Entrypoint, Befehl, Labels und `ERP_GERMANY_VERSION`. |

## apps.json im Build

frappe_docker übergibt `apps.json` als BuildKit-Secret, und weil BuildKit den Inhalt eines Secrets nicht in den Schlüssel seines Caches aufnimmt, setzte dieses Rezept dazu `CACHE_BUST` auf die Prüfsumme der Datei. Damit baute jede Änderung von `apps.json` die ganze Bench neu. Jetzt liest die Stufe `app-lists` `apps.json` über einen Bind-Mount aus dem Build-Kontext und teilt es mit `python -m erp_germany_tools split-apps` in zwei Dateien im Format von frappe_docker: `core.json` mit allen Apps außer denen aus `OWN_APPS` in `erp_germany_tools/apps.py` und `own.json` mit diesen. `builder` und `own` binden je eine der Dateien ein, und BuildKit nimmt deren Inhalt in den Schlüssel des Caches auf. Ändert sich nur der Pin einer eigenen App, bleibt `core.json` gleich, und nur `own` läuft neu. `apps.json` enthält nur öffentliche Adressen und Tags, ein Secret braucht es nicht; in keiner Schicht des Images landet die Datei.

- `bench init --apps_path=/opt/frappe/apps.json` holt jede App aus `core.json` mit `git clone --branch <tag>`. `git clone` nimmt für `--branch` auch Tags, deshalb steht in `apps.json` unter `branch` das Release-Tag.
- bench installiert die Apps in der Reihenfolge von `apps.json`. `erpnext` steht deshalb vor allen Apps, die darauf aufbauen, und die Apps aus `OWN_APPS` stehen nach allen anderen; beides prüft `validate`.
- bench installiert jede App mit einem eigenen `uv pip install -e`. uv löst dabei wie pip nur die Anforderungen dieser App auf und prüft sie nicht gegen die Pakete, die schon in der Umgebung liegen. So könnte eine App ein Paket, das Frappe festlegt, aus dessen Bereich schieben: ERPNext verlangt `holidays~=0.87`, holidays 0.110 verlangt `python-dateutil>=4`, Frappe aber `python-dateutil~=2.9.0.post0`. Deshalb holt `builder` vor `bench init` die `pyproject.toml` von Frappe aus `FRAPPE_PATH` zum Tag `FRAPPE_BRANCH` (ein Klon ohne die übrigen Dateien), schreibt mit `python -m erp_germany_tools.constraints` ihre Abhängigkeiten aus `[project]` so, wie sie dort stehen, nach `/home/frappe/frappe-constraints.txt` und nennt die Datei in `UV_CONSTRAINT`. Damit gelten sie für jedes `uv pip install` von `bench init` und, weil `own` auf `builder` aufbaut, von `bench get-app`: uv wählt Versionen, die zu Frappe passen, im Beispiel holidays 0.109, oder bricht den Build ab, wenn es keine gibt. Die Constraints folgen dem Pin von Frappe von selbst und kommen nicht ins Image. Der Site-Test prüft mit `pip check` weiter, dass sich alle Pakete vertragen, auch die, die Frappe nur über andere Pakete mitbringt.
- Die Stufe `own` holt die Apps aus `own.json` in ihrer Reihenfolge mit `bench get-app --skip-assets --branch <tag> <url>` und baut danach ihre Assets mit einem `bench build --apps <app>,<app>`, so wie `bench init` alle Apps holt und dann einmal baut.
- bench legt jede App unter dem Namen aus ihrer `pyproject.toml` ab. Für `erpnext_pdf-on-submit` ist das `pdf_on_submit`. Unter diesem Namen erwarten sie auch `bench --site <site> install-app` und `bench new-site --install-app`.
- Der Site-Test vergleicht die Apps im Image mit `apps.json` und der App `erp_germany` und fällt auf, wenn eine fehlt.

## Schichten des Images

Ein Cluster lädt bei einem neuen Image nur die Schichten, die es noch nicht hat. Bis 16.61.0-21 änderte jedes Release fast das ganze Image: Von 19 Schichten mit 1,42 GB komprimiert für `linux/amd64` bekamen beim Wechsel von 16.61.0-20 auf 16.61.0-21, der nur Bankbote von v0.9.1 auf v0.10.0 hob, 12 einen neuen Digest, darunter die beiden größten mit 749 und 514 MB; neu zu laden waren rund 1,38 GB. Dafür gab es drei Gründe:

1. **Die Stufe `base` lief bei jeder Veröffentlichung ohne Cache**, damit die Debian-Pakete aktuell sind. Ihre Schichten sind nicht reproduzierbar: Zwischen den beiden Releases hatte sich kein Debian-Paket geändert, aber Zeitstempel, die `.pyc`-Dateien von bench, Caches von pip und npm, das Git-Verzeichnis von nvm, der Cache von fontconfig und die Logs von dpkg und apt. Weil `builder` auf `base` aufbaut, lief damit auch `bench init` neu.
2. **Die ganze Bench war eine Schicht** aus einem einzigen `bench init` über alle Apps, und `CACHE_BUST` baute sie bei jeder Änderung von `apps.json` neu.
3. **Der Build der Bench ist nicht reproduzierbar.** Auch ohne Änderung der Quellen unterscheiden sich zwei Builds: Die RTL-Bundles von Frappe, ERPNext, HRMS und banking (`public/dist/css-rtl`) bekommen andere Namen, Erweiterungen in C wie `MySQLdb` werden mit anderem Inhalt übersetzt, `.pyc`-Dateien und alle Zeitstempel ändern sich. Von den rund 78.500 Dateien der Bench hatten zwischen 16.61.0-20 und 16.61.0-21 1.567 einen anderen Inhalt, 135 kamen hinzu und 103 fielen weg; nur 68 davon gehörten zu Bankbote. Fast alle Dateien hatten andere Zeitstempel.

Die Schichten sind deshalb nach der Häufigkeit ihrer Änderungen geordnet, und eine Schicht entsteht nur dann neu, wenn sich ihre Eingaben ändern:

| Schichten | Ändern sich mit |
|---|---|
| Basis-Image und Stufe `base` (Debian, Python, Node.js, wkhtmltopdf, Chromium, bench) | dem Digest des Basis-Images, Änderungen der Anweisungen von `base` |
| Updates von Debian | neuen Updates in Debian, siehe unten |
| Startskripte | den Startskripten |
| Bench aus `core`: Frappe, ERPNext und alle Apps außer denen aus `OWN_APPS`, mit Python-Umgebung, gebauten Assets, Übersetzungen und den verbliebenen Node.js-Paketen | `FRAPPE_BRANCH`, den Pins dieser Apps, `base`, `erp_germany_tools/constraints.py`, `erp_germany_tools/node_modules.py` |
| was die Apps aus `OWN_APPS` und die App `erp_germany` der Bench hinzufügen oder ändern | jedem Pin einer App aus `OWN_APPS`, dem Ordner `erp_germany/`, allem oben |

**Die eigenen Apps.** Die Stufe `own` baut auf der Bench von `builder` auf, nicht auf der gekürzten von `core`, denn `bench build` braucht die Node.js-Pakete, die `core` entfernt. Sie holt die eigenen Apps, baut ihre Assets, kürzt die Node.js-Pakete und verschiebt die Assets wie `core`. `python -m erp_germany_tools bench-delta` vergleicht diese Bench Datei für Datei mit der aus `core` und kopiert nach `/home/frappe/own/bench`, was hinzukommt oder sich ändert, mit Rechten und Links. Als Änderung zählen Art, Rechte, Ziel eines Links und Inhalt einer Datei, ein anderer Zeitstempel allein nicht. Was die Bench aus `core` hat und diese nicht mehr, steht in `/home/frappe/own/removed`; `backend` entfernt es vor dem Kopieren, eine leere Liste ergibt eine leere Schicht. So bleiben die geteilten Dateien klein: `sites/apps.txt` und `sites/apps.json` kommen als Ganzes neu, `assets/assets.json` und `assets/assets-rtl.json` ebenso, denn der Build von Frappe ergänzt diese Manifeste um die Bundles der gebauten Apps. In die Python-Umgebung kommen nur die Dateien, die `pip install -e` für die eigenen Apps und ihre Abhängigkeiten schreibt. Die Assets einer App liegen in der App selbst (`apps/<app>/<app>/public`), `assets/<app>` ist ein Link dorthin. Der Build mit `--apps` baut zusätzlich die Inseln von Frappe neu (`build_framework_islands` und `build_page_islands`); was dabei gleich herauskommt, fällt durch den Vergleich des Inhalts heraus.

**Gemessen** für `linux/amd64`, Image mit den Pins von 16.61.0-21 gegen dasselbe Rezept mit Bankbote v0.9.1, beide aus demselben Cache:

| Schicht | komprimiert | neu, wenn nur Bankbote sich ändert |
|---|---:|---|
| Basis-Image `python:3.14-slim-trixie` (4 Schichten) | 43,6 MB | nein |
| `base`: Verzeichnisse und Dateien von frappe_docker (4 Schichten) | 0,0 MB | nein |
| `base`: Debian-Pakete, Node.js, wkhtmltopdf, Chromium, bench | 514,6 MB | nein |
| `base`: Chromium ohne Font-Hinting (`dpkg-divert`) | 92,4 MB | nein |
| `backend`: Updates von Debian | 7,7 MB | nein |
| `backend`: Startskripte (5 Schichten) | 0,0 MB | nein |
| `backend`: Bench aus `core` | 740,2 MB | nein |
| `backend`: Arbeitsverzeichnis, Rechte der Bench, Entfernen aus `own` (3 Schichten, leer oder fast leer) | 0,0 MB | nein |
| `backend`: was die eigenen Apps hinzufügen oder ändern | 8,1 MB | ja |

Für ein Release nur von Bankbote sind damit 8,1 MB zu laden statt rund 1,38 GB. Der Unterschied aus `own` umfasst 2.522 neue und 4 geänderte Dateien mit 25,2 MB unkomprimiert: die vier Apps unter `apps/`, ihre Einträge in der Python-Umgebung und die geänderten `sites/apps.txt`, `sites/apps.json`, `assets/assets.json` und `logs/bench.log`. Die Inseln von Frappe kommen beim zweiten Build gleich heraus und fallen durch den Vergleich weg. Eine Schicht je eigener App lohnt sich bei dieser Größe nicht: Die geteilten Dateien müssten ohnehin in einer gemeinsamen Schicht liegen, und alle vier zusammen sind kleiner als eine einzelne Schicht, die heute bei jedem Release neu kommt.

**Updates von Debian.** Bisher lief bei jeder Veröffentlichung die ganze Stufe `base` ohne Cache, und mit ihr alles darauf. Jetzt läuft nur `debian-updates` ohne Cache: `apt-get --simulate --with-new-pkgs upgrade` auf `base` listet jedes Paket mit Update als `name=version`. `backend` bindet diese Liste ein und installiert genau diese Versionen, mit `--force-confold`, damit die angepasste Konfiguration von nginx bleibt, und setzt danach die Gruppenrechte von `base` erneut. BuildKit nimmt den Inhalt der Liste in den Schlüssel des Caches auf, die Schicht entsteht also nur neu, wenn Debian neue Updates hat; sie wächst, bis ein neuer Digest des Basis-Images (Dependabot, wöchentlich) `base` neu baut und die Liste wieder leer ist. Debian-Pakete sind damit auf demselben Stand wie bisher. Die Bench wird gegen `base` ohne diese Updates gebaut; innerhalb einer Debian-Version ändern Updates die Schnittstellen der Bibliotheken nicht. bench, yarn und Node.js 24 aus nvm in `base` kommen nicht mehr mit jeder Veröffentlichung neu, sondern mit jedem Neubau von `base`.

**Der Cache trägt die Reproduzierbarkeit.** Gleiche Digests für unveränderte Eingaben gibt es, weil BuildKit die Schichten aus dem Cache nimmt (`ghcr.io/encircle360-oss/erp-germany:buildcache` und `:buildcache-arm64`, `mode=max`), nicht, weil ein neuer Build dieselben Bytes ergäbe. Ein Neubau der Bench mit denselben Pins ergibt wegen Punkt 3 oben andere Dateien. Zeitstempel auf `SOURCE_DATE_EPOCH` zu setzen (`rewrite-timestamp`) hilft dagegen nicht und schadet: Python prüft eine `.pyc`-Datei am Zeitstempel ihrer Quelle, und mit geänderten Zeitstempeln übersetzte jeder Start alle Module neu. Fehlt der Cache, etwa nach dem Löschen des Pakets `buildcache`, oder ändert sich `base`, entstehen die großen Schichten einmal neu, und das nächste Release lädt wieder alles. Die Prüfung der Schichten in der CI (siehe [Entwicklung](entwicklung.md#ci)) baut das Image zweimal aus demselben Cache, mit Bankbote auf dem gepinnten und auf dem vorherigen Release, und schlägt fehl, wenn das zweite mehr als 60 MB komprimierter Schichten braucht, die das erste nicht hat.

Was bleibt, wie es war: dieselben Apps in denselben Versionen, dieselben Pfade (`/home/frappe/frappe-bench`, Assets unter `assets`, `sites/assets` als Link, den `entrypoint.sh` beim Start anlegt), dieselben Volumes, derselbe Entrypoint und Befehl.

## Die App erp_germany

Die App `erp_germany` ist die einzige App aus diesem Repository. Sie zeigt in ERPNext den Arbeitsbereich „ERP-Germany“ mit der Version des Images, den Apps der Site und dem Kasten „Über ERP-Germany“, siehe [Apps](apps.md#erp-germany). Ihr Ordner `erp_germany/` ist eine gewöhnliche Frappe-App mit `pyproject.toml` und dem Paket `erp_germany/erp_germany`.

**Wie sie ins Image kommt.** Das Image holt sie nicht aus einem Repository wie die Apps aus `apps.json`, sondern aus dem Build-Kontext. Ein eigenes `RUN` der Stufe `own` bindet den Ordner `erp_germany/` ein, nach den Apps aus `OWN_APPS` und vor dem Kürzen der Node.js-Pakete, und installiert die App so, wie `bench get-app` es tut:

1. Der Ordner kommt nach `apps/erp_germany`, ohne `__pycache__`.
2. `uv pip install --editable apps/erp_germany --python env/bin/python` installiert das Paket in die Python-Umgebung der Bench, mit demselben Befehl, den bench für jede App nimmt, und unter denselben Constraints aus `UV_CONSTRAINT`; Abhängigkeiten hat es keine.
3. `sites/apps.txt` bekommt die Zeile `erp_germany`, und `sites/apps.json`, das Verzeichnis der Apps, das bench schreibt, einen Eintrag mit der Version der App. Einen Branch und einen Commit hat dieser Eintrag nicht, denn der Ordner ist kein Git-Repository.
4. `bench build --apps erp_germany` legt die Assets an; die App hat keine Bundles, nur ihre Bilder und Symbole unter `public/`, die unter `/assets/erp_germany/` erreichbar werden.

Danach kürzt und verschiebt das nächste `RUN` die Bench wie bisher, und `bench-delta` nimmt die App mit den Dateien der eigenen Apps in die kleine Schicht aus `own`. Ändert sich nur der Ordner `erp_germany/`, laufen nur dieses `RUN` und die Schritte danach neu; die eigenen Apps kommen aus dem Cache. Der Pfad `erp_germany/**` steht deshalb unter den Pfaden des Workflows Image, und ein Test prüft, dass jeder Ordner, den das `Containerfile` aus dem Build-Kontext einbindet, dort steht.

**Woher die Version kommt.** Die App fragt nicht das Netz. Das Build-Argument `VERSION`, aus dem auch das Label `org.opencontainers.image.version` entsteht, setzt `backend` am Ende als Umgebungsvariable `ERP_GERMANY_VERSION`: bei einem Release das Git-Tag, etwa `v16.61.0-29`, sonst die Ausgabe von `git describe`, etwa `v16.61.0-28-3-g0123abc`, und `dev` bei einem Build ohne das Argument. Die Anweisung `ENV` steht nach dem letzten `RUN` und ändert keine Schicht, nur die Konfiguration des Images, wie die Labels. Die App liest die Variable bei jedem Aufruf des Arbeitsbereichs und zeigt sie ohne das führende `v`, also wie das Image-Tag. Fehlt sie, etwa in einer Entwicklungs-Bench, zeigt sie „unbekannt (läuft nicht aus einem Image von ERP-Germany)“. Eine andere Version setzt, wer `ERP_GERMANY_VERSION` in der Umgebung eines Dienstes überschreibt; das ist nicht vorgesehen.

Die eigene Version der App, die pip und bench sehen, ist davon getrennt: Sie folgt dem Release, `16.61.0.29` für `v16.61.0-29`, siehe [Versionierung](versionierung.md#die-app-erp_germany).

## Labels

| Label | Inhalt |
|---|---|
| `org.opencontainers.image.source` | `https://github.com/encircle360-oss/erp-germany` |
| `org.opencontainers.image.url` | `https://github.com/encircle360-oss/erp-germany` |
| `org.opencontainers.image.documentation` | `https://github.com/encircle360-oss/erp-germany#readme` |
| `org.opencontainers.image.vendor` | `encircle360 GmbH` |
| `org.opencontainers.image.authors` | `encircle360 GmbH and contributors <oss@encircle360.com>` |
| `org.opencontainers.image.title` | `ERP-Germany` |
| `org.opencontainers.image.description` | eine Zeile auf Englisch |
| `org.opencontainers.image.licenses` | `Apache-2.0 AND MIT AND GPL-3.0-only AND GPL-3.0-or-later AND AGPL-3.0-only AND AGPL-3.0-or-later`: das Rezept (Apache-2.0, das `Containerfile` MIT) und die Apps im Image; Einzelheiten nennt das [README](../README.md#lizenz) |
| `org.opencontainers.image.version` | aus dem Build-Argument `VERSION`, Vorgabe `dev`; `build.sh` setzt es auf die Ausgabe von `git describe --tags --always --dirty`, die CI bei einem Release auf das Tag und sonst ebenfalls auf `git describe`. Derselbe Wert steht in der Umgebungsvariablen `ERP_GERMANY_VERSION`, siehe [Die App erp_germany](#die-app-erp_germany) |
| `org.opencontainers.image.base.name` | das Basis-Image, `docker.io/library/python:3.14-slim-trixie` |

Das Label `org.opencontainers.image.source` verbindet das Paket in der GitHub Container Registry mit diesem Repository. Die Labels eines Images zeigt `docker image inspect --format '{{json .Config.Labels}}' <image>`.

Neue Tags zeigen auf einen Index mit einem Image je Plattform. Für ein solches Image liest die GitHub Container Registry Beschreibung, Quelle und Lizenz aus den Annotationen des Index, nicht aus den Labels ([Working with the Container registry](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry#adding-a-description-to-multi-arch-images)). Der Job „Publish the image“ übernimmt `org.opencontainers.image.description`, `org.opencontainers.image.source` und `org.opencontainers.image.licenses` deshalb aus den Labels in den Index.

## Was im Image steckt

| Was | Wo oder wie |
|---|---|
| Bench | `/home/frappe/frappe-bench` mit `apps/`, der Python-Umgebung `env/`, `sites/`, `logs/` und den Assets unter `assets/`; Arbeitsverzeichnis des Images |
| Benutzer | `frappe`, UID 1000, Gruppe 0; das Image läuft nicht als root |
| Volumes | `/home/frappe/frappe-bench/sites` und `/home/frappe/frappe-bench/logs` |
| Entrypoint | `/usr/local/bin/entrypoint.sh` verlinkt beim Start die Assets des Images nach `sites/assets` und führt dann `/usr/local/bin/erp-germany-entrypoint.sh` mit dem Befehl aus. So passen die Assets im Volume immer zum laufenden Image. Das Skript führt jeden Befehl außer dem Webserver unverändert aus. |
| Flow-Server | Beim Befehl `gunicorn` oder `start.sh` bleibt `erp-germany-entrypoint.sh` PID 1, startet gunicorn und daneben `bench flow-server serve` und startet den Flow-Server neu, wenn er endet; Socket unter `/home/frappe/frappe-bench/flow-server`. `ERP_GERMANY_FLOW_SERVER=off` schaltet das ab. Einzelheiten in [Betrieb](betrieb.md#flow-server). |
| Befehl (Vorgabe) | `start.sh` startet gunicorn auf Port 8000. `GUNICORN_WORKERS` (Vorgabe 2), `GUNICORN_THREADS` (4) und `GUNICORN_TIMEOUT` (120 Sekunden) steuern ihn. |
| Frontend | `nginx-entrypoint.sh` startet nginx auf Port 8080 (`NGINX_LISTEN_PORT`). nginx liefert Assets und Dateien aus und leitet alles andere an `BACKEND` und `SOCKETIO` weiter, siehe [Betrieb](betrieb.md#reverse-proxy). |
| Websocket | `node /home/frappe/frappe-bench/apps/frappe/socketio.js` auf Port 9000, sofern `socketio_port` in `common_site_config.json` keinen anderen nennt |
| Worker und Scheduler | `bench worker --queue <queues>` und `bench schedule` |
| `ERP_GERMANY_VERSION` | die Version des Images wie im Label `org.opencontainers.image.version`, etwa `v16.61.0-29`; die App `erp_germany` zeigt sie ohne das `v` |
| Python, Node.js | Python 3.14 aus dem Basis-Image, Node.js 24 über nvm unter `/home/frappe/.nvm` |
| PDF | wkhtmltopdf 0.12.6.1-3, Chromium unter `/usr/lib/chromium/chromium-headless-shell` und die Bibliotheken für WeasyPrint. Welcher Generator ein PDF erzeugt, wählt Frappe 16 nach dem Feld „PDF-Generator“ des Druckformats, sonst nach der Vorgabe in den Druckeinstellungen: wkhtmltopdf, chrome oder PlutoPrint, auf einer neuen Site chrome. Typst und WeasyPrint gibt es nur für Druckformate aus dem Print Format Editor, dem visuellen Editor für Druckformate (`resolve_pdf_generator` in `frappe/utils/print_utils.py`). |
| Ghostscript | für die Umwandlung in PDF/A-3 durch eu_einvoice |
| Clients und Werkzeuge | `mariadb` und `psql` für `bench` und Sicherungen, restic und gpg, wait-for-it, jq, git, curl, vim |

Alle Dienste laufen aus demselben Image, nur mit anderem Befehl. Welcher Dienst welchen Befehl bekommt, zeigt [examples/compose.yaml](../examples/compose.yaml).

### Ghostscript

eu_einvoice wandelt ein PDF in PDF/A-3 um, bevor es die XML einer ZUGFeRD-Rechnung einbettet. Dafür ruft es Ghostscript (`gs`) auf und braucht das ICC-Profil `srgb.icc` in dessen Suchpfad. Ist `gs` nicht installiert, überspringt eu_einvoice die Umwandlung ohne Meldung und bettet die XML in das ursprüngliche PDF ein. Schlägt die Umwandlung fehl, schreibt es einen Eintrag ins Fehlerprotokoll und bettet ebenfalls in das ursprüngliche PDF ein (`eu_einvoice/european_e_invoice/einvoice.py`, Funktion `attach_xml_to_pdf`). frappe_docker installiert Ghostscript nicht, deshalb kommt es hier dazu. Der Site-Test prüft, dass `gs` und `srgb.icc` im Image sind.

### Chromium

`INSTALL_CHROMIUM=true` installiert `chromium-headless-shell` aus Debian. Frappe nutzt Chromium, wenn ein Druckformat oder die Druckeinstellungen den PDF-Generator „chrome“ wählen. Den Pfad liest Frappe aus `chromium_path` in `common_site_config.json`. Fehlt der Eintrag, lädt Frappe beim ersten Gebrauch selbst ein Chromium in das Verzeichnis `chromium` der Bench (`find_or_download_chromium_executable` in `frappe/utils/print_utils.py`). Im Container liegt dieses Verzeichnis nicht in einem Volume, und der Download braucht Internetzugang. Das Beispiel für docker compose setzt `chromium_path` deshalb auf `/usr/lib/chromium/chromium-headless-shell`. Der Site-Test setzt den Eintrag genauso und erzeugt mit beiden Generatoren je ein PDF: mit wkhtmltopdf über `frappe.utils.pdf.get_pdf`, Seitenzahlen im Footer eingeschlossen, und mit Chromium über `frappe.get_print`, den Weg des Druck-Knopfs. Dazu druckt er die Formate von ERPNext, Briefbote und Steuerbote, siehe [Entwicklung](entwicklung.md#lokaler-build-und-site-test).

**Ohne Font-Hinting.** `chromium-headless-shell` setzt Text mit Font-Hinting, solange man es nicht abschaltet: Es rundet die Breite jedes Zeichens einer Webschrift wie Inter auf ganze Pixel, und im PDF stehen die Buchstaben dann ungleichmäßig weit auseinander, bei Briefbote um bis zu rund 5 % je Ziffer. Eine Einstellung in fontconfig ändert daran nichts, nur der Schalter `--font-render-hinting=none`. Frappe startet das Programm aus `chromium_path` mit festen Schaltern und nimmt keine weiteren an. Deshalb verlegt das Image das Programm mit `dpkg-divert` nach `/usr/lib/chromium/chromium-headless-shell.real` und legt an seinen Pfad ein Skript, das es mit `--font-render-hinting=none` startet. `chromium_path` bleibt `/usr/lib/chromium/chromium-headless-shell`, bestehende Einstellungen gelten weiter. Frappe räumt das Chromium eines beendeten Workers nur auf, wenn der Prozess das Programm aus `chromium_path` ist; das ist er nun nicht mehr. Das Skript startet Chromium deshalb über `setpriv --pdeathsig KILL`, so dass der Kernel es beendet, wenn sein Worker endet. wkhtmltopdf ist davon nicht berührt.

## Node.js-Pakete nach dem Build

`bench init` installiert die Node.js-Abhängigkeiten jeder App und der Oberflächen in den Apps (etwa `hrms/frontend`, `frappe/flow`, `erpnext/islands`) und baut damit die Assets. Danach liegen in der Bench rund 2,6 GB `node_modules` in über 230.000 Dateien, fast alles Compiler, Bundler und esbuild-Programme, die zur Laufzeit niemand startet. Scanner melden ihre Schwachstellen trotzdem, denn sie sehen nur, was im Image liegt.

Die Stufen `core` und `own` rufen deshalb `python -m erp_germany_tools.node_modules` auf (`erp_germany_tools/node_modules.py`, dasselbe wie `python -m erp_germany_tools prune-node-modules`). Die Werkzeuge kommen über einen Bind-Mount in den Build und landen nicht im Image; `core` bindet nur `erp_germany_tools/__init__.py` und `erp_germany_tools/node_modules.py` ein, damit eine Änderung an anderen Werkzeugen die große Schicht der Bench nicht neu entstehen lässt. Behalten wird, was nach dem Build noch geladen wird, jeweils mit allen Paketen, von denen es abhängt:

- **Socket.IO:** die Pakete, die `apps/frappe/socketio.js` und alles, was es über relative Pfade lädt, mit `require` oder `import` einbinden, dazu die des Verzeichnisses `realtime` jeder App, aus dem der Server `<app>/realtime/handlers.js` lädt. Heute sind das `socket.io`, `@redis/client` und `cookie`.
- **Website Themes:** Speichert jemand ein Website Theme, übersetzt Frappe dessen SCSS mit `node generate_bootstrap_theme.js`. Behalten werden deshalb die Pakete, die dieses Skript über relative Pfade lädt (`sass`, dazu `fast-glob` und `chalk` aus `esbuild/utils.js`), und jedes Paket, das die SCSS-Dateien unter `<app>/<app>/public` mit `@import`, `@use` oder `@forward` einbinden, etwa `bootstrap`.
- **Bibliotheken für den Browser:** jedes Paket, das die gebauten Assets oder die Quellen einer App als `assets/<app>/node_modules/<paket>` nennen, etwa `qz-tray` und `js-sha256` für den Direktdruck, `html5-qrcode` für den Scanner, `frappe-gantt`, `photoswipe`, `ace-builds` und `occt-import-js` für 3D-Modelle in ERPNext.

Alles andere fällt weg: die `node_modules` der Oberflächen in den Apps ganz, aus jedem übrigen `node_modules` alle nicht behaltenen Pakete und jeder Eintrag mit Punkt am Anfang, also `.bin`, Caches wie `.cache` und Build-Ausgaben wie `.vite`. Ein verschachteltes `node_modules`, aus dem etwas behalten wird, etwa unter `<app>/realtime`, wird gekürzt statt gelöscht. Links namens `node_modules`, die danach ins Leere zeigen, entfernt der Schritt ebenfalls, etwa `apps/hrms/hrms/public/node_modules`, auf den `sites/assets/hrms` verweist.

Der Schritt bricht den Build ab, statt ein unvollständiges Image zu bauen, wenn einem behaltenen Paket eine reguläre Abhängigkeit fehlt oder ein behaltenes Paket danach nicht mehr da ist. Er folgt keinem Link aus der Bench hinaus: Ist eine App oder ihr `node_modules` ein Link, bricht er ab, und das `node_modules` eines behaltenen Pakets bleibt unberührt, wenn eines von beiden ein Link ist. Abhängigkeiten eines Pakets, das selbst ein Link ist (etwa `link:` bei yarn), sucht er vom Link aus, nicht vom Ziel aus wie Node.js. Im Image nutzen das nur die Oberflächen von Insights und CRM, deren `node_modules` `@framework/ui` mit `link:../../frappe/ui` auf das Verzeichnis `ui` von Frappe verlinkt; dieses `node_modules` fällt ganz weg, der Link wird dabei entfernt, sein Ziel bleibt.

Was dadurch nicht mehr geht:

- **`bench build` im Container**, und damit auch `bench get-app`, das die Assets der neuen App so baut. Neue Assets brauchen ohnehin ein neues Image, denn auch eine neue App kommt über `apps.json` und einen neuen Build. Wer für ein eigenes Image alle Pakete behalten will, lässt den Aufruf von `erp_germany_tools.node_modules` in `core` und `own` weg.
- **Bundles von Frappe Studio.** Veröffentlicht man eine App aus Frappe Studio, baut Frappe ihr Bundle mit yarn und vite aus `frappe/studio/frontend`; diese Pakete fehlen, und der Build der Studio-App scheitert mit einem Eintrag im Fehlerprotokoll. Der Lauf nach `bench migrate` baut nur bereits veröffentlichte Studio-Apps neu und meldet Fehler nur.
- **Bibliotheken unter `/assets/<app>/node_modules`, die nirgends wörtlich stehen.** Behalten wird nur, was die Assets oder Quellen einer App als Pfad nennen. Setzt eigener Code den Pfad erst zur Laufzeit zusammen oder steht er nur in der Datenbank, etwa in einem Client Script, einer Web Page oder einem Print Format, antwortet nginx darauf mit 404.
- **Lizenz und Autor der JavaScript-Pakete in Frappe.** Die Seite `/attribution` und die SBOM, die Frappe in „Installed Applications“ mit „Generate SBOM“ erzeugt, lesen beides aus dem `package.json` eines Pakets unter `node_modules`. Für die entfernten Pakete nennen sie nur noch Name und Version aus `yarn.lock`.

Ein Teil der entfernten Pakete steckt gebündelt in den Assets unter `<app>/<app>/public`, etwa Vue in den Bundles von Frappe unter `dist` und frappe-ui in `hrms/public/frontend`, `insights/public/frontend` und `crm/public/frontend`. Scanner und die SBOM des Images erkennen ein Paket an seinem `package.json` unter `node_modules`, diese Bibliotheken sehen sie danach nicht mehr. Eine Schwachstelle darin meldet der Scan des Images also nicht; behoben wird sie mit einer Version der App, deren Assets mit der korrigierten Bibliothek gebaut sind.

Der Site-Test startet den Socket.IO-Server, lädt jede `realtime/handlers.js` der Apps, ruft über nginx jede Bibliothek ab, die die gebauten Assets unter `node_modules` nennen, prüft jedes Verzeichnis unter `node_modules`, das sie nennen, und speichert ein eigenes Website Theme.

## Woher das Deutsche kommt

ERP-Germany übersetzt nichts selbst und ändert keine App. Die deutschen Teile kommen aus Frappe, ERPNext und den Apps:

- **Oberfläche.** Frappe, ERPNext und HRMS bringen ihre deutsche Übersetzung als `locale/de.po` mit. Sie entsteht in der Community über [Crowdin](https://crowdin.com/project/frappe). Die Apps von ALYF haben eigene Dateien `locale/de.po`, Steuerbote `steuerbote/translations/de.csv`, Briefbote `briefbote/translations/de.csv`, Bankbote `bankbote/translations/de.csv` und Automatisierungsbote `automatisierungsbote/translations/de.csv`. Die Sprache gilt für die ganze Site in den Systemeinstellungen und kann je Benutzer abweichen.
- **Formate.** Wählt man im Einrichtungsassistenten das Land Deutschland, übernimmt Frappe dessen Vorgaben: Datum `dd.mm.yyyy`, Uhrzeit `HH:mm`, Zahlen `#.###,##`, Währung EUR und Zeitzone Europe/Berlin (`frappe/geo/country_info.json`).
- **Kontenrahmen und Steuervorlagen.** ERPNext bringt die Vorlagen „SKR03 mit Kontonummern“ und „SKR04 mit Kontonummern“ mit und legt beim Anlegen einer Firma mit dem Land Deutschland passende Steuervorlagen an, siehe [Apps](apps.md#erpnext).
- **Deutsche Funktionen.** Registerangaben, USt-IdNr.-Prüfung, Summen- und Saldenliste, DATEV, E-Rechnungen, EBICS, ELSTER, Druckformate nach DIN 5008 und elektronische Kontoauszüge kommen aus den Apps erpnext_germany, erpnext_datev, eu_einvoice, banking, Steuerbote, Briefbote und Bankbote, siehe [Apps](apps.md). banking ist im Image, wird aber von den Beispielen nicht installiert, wie CRM.
