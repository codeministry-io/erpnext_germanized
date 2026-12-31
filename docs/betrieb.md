# Betrieb

Diese Seite beschreibt, wie das Image läuft: mit docker compose nach [examples/compose.yaml](../examples/compose.yaml) oder auf Kubernetes mit dem Helm-Chart von Frappe. Dazu kommen Volumes, Sicherungen, Updates, die App erp_germany auf einer bestehenden Site, Scheduler und Worker, der Flow-Server und der Reverse Proxy davor. Was im Image steckt, beschreibt [Architektur](architektur.md), welche Tags es gibt, [Versionierung](versionierung.md).

Die Befehle unten laufen im Verzeichnis mit `compose.yaml`. `<site>` steht für den Namen der Site, im Beispiel `erp.localhost`.

## Dienste

Alle Dienste mit Ausnahme von Datenbank und Redis laufen aus demselben Image, nur mit anderem Befehl. Das Beispiel übernimmt Aufbau und Befehle aus `pwd.yml` von [frappe_docker](https://github.com/frappe/frappe_docker) v4.2.0.

| Dienst | Aufgabe |
|---|---|
| `configurator` | läuft bei jedem `docker compose up` einmal und schreibt Datenbank, Redis, Port des Websockets und `chromium_path` in `sites/common_site_config.json` |
| `create-site` | läuft bei jedem `docker compose up` einmal und legt die Site mit allen Apps außer den optionalen banking, CRM, Versandbote, Kanzleibote und Automatisierungsbote an, wenn es sie noch nicht gibt |
| `backend` | gunicorn auf Port 8000, daneben der [Flow-Server](#flow-server) von Frappe |
| `frontend` | nginx auf Port 8080, im Beispiel als Port 8080 des Rechners veröffentlicht |
| `websocket` | socket.io auf Port 9000 für Benachrichtigungen und Aktualisierungen in Echtzeit |
| `queue-short`, `queue-long` | Worker für Hintergrundjobs, `queue-short` für die Queues `short` und `default`, `queue-long` für `long`, `default` und `short`; beide erreichen den Flow-Server über das Volume `flow-server` |
| `scheduler` | startet die geplanten Jobs der Apps |
| `db` | MariaDB 11.8 mit `utf8mb4` und `utf8mb4_unicode_ci` |
| `redis-cache`, `redis-queue` | Redis 6.2 für Cache und Queues |

## Mit docker compose

Den ersten Start beschreibt der [Schnellstart](../README.md#schnellstart). Danach gilt:

```bash
docker compose ps                        # state of all services
docker compose logs -f backend           # logs of one service
docker compose exec backend bench --site <site> list-apps
docker compose down                      # stops everything, the volumes stay
```

`docker compose down -v` löscht zusätzlich alle Volumes und damit Datenbank, Sites und Dateien.

Einstellungen im Beispiel:

- **Image und Tag** stehen einmal unter `x-erpnext`, Site-Name und Passwörter einmal unter `x-site`. Für eine dauerhafte Installation gehört dort ein volles Tag wie `16.60.0-1` hin, siehe [Versionierung](versionierung.md#wie-nutzer-pinnen).
- **Der Name der Site** ist `erp.localhost`. Soll die Site unter einer eigenen Domain laufen, ist es am einfachsten, die Site von Anfang an nach der Domain zu nennen, etwa `erp.example.com`. bench hat keinen Befehl, der eine Site umbenennt.
- **Passwörter** setzt `create-site` nur beim Anlegen der Site, MariaDB das Root-Passwort nur beim ersten Start. Das Passwort des Administrators ändert danach `bench --site <site> set-admin-password`.
- **Projektname** ist `erp-germany` (Feld `name` oben in der Datei). Die Volumes heißen deshalb etwa `erp-germany_sites`, gleich in welchem Verzeichnis die Datei liegt.

## Auf Kubernetes

Für Kubernetes gibt es das offizielle Helm-Chart [frappe/helm](https://github.com/frappe/helm), Chart `erpnext` aus dem Repository `https://helm.erpnext.com`. Das Chart ist für die Images aus frappe_docker gebaut und startet dieselben Befehle wie das Beispiel für docker compose: `nginx-entrypoint.sh`, gunicorn, `bench worker`, `bench schedule` und `socketio.js`. Dieses Image hat denselben Aufbau. Diese Werte reichen für eine Site mit allen Apps außer dem optionalen CRM, hier für das Chart in Version 8.0.93:

```yaml
# custom-values.yaml for the chart erpnext 8.0.93
image:
  repository: ghcr.io/encircle360-oss/erp-germany
  tag: "16.61.0-29"
  pullPolicy: IfNotPresent

persistence:
  worker:
    storageClass: CHANGE_ME # a storage class with ReadWriteMany

mariadb-sts:
  enabled: true
  rootPassword: CHANGE_ME
  image:
    tag: "11.8"
  myCnf: |
    [mysqld]
    skip-character-set-client-handshake
    skip-innodb-read-only-compressed
    character-set-server=utf8mb4
    collation-server=utf8mb4_unicode_ci
    innodb-snapshot-isolation=OFF

jobs:
  createSite:
    enabled: true
    siteName: erp.example.com
    adminPassword: CHANGE_ME
    installApps:
      - erpnext
      - hrms
      - erpnext_germany
      - erpnext_datev
      - eu_einvoice
      - pdf_on_submit
      # - banking # optional, see docs/apps.md
      - insights
      # - crm # optional, see docs/apps.md
      - bankbote
      - forderungsbote
      # - versandbote # optional, see docs/apps.md
      # - kanzleibote # optional, see docs/apps.md
      # - automatisierungsbote # optional, see docs/apps.md
      - briefbote
      - steuerbote
      - erp_germany
```

```bash
helm repo add frappe https://helm.erpnext.com
helm upgrade --install frappe-bench --namespace erpnext --create-namespace frappe/erpnext --version 8.0.93 -f custom-values.yaml
```

Geprüft ist das Beispiel gegen das Chart 8.0.93: `helm template` rendert es ohne Fehler, kubeconform findet in den Manifesten keinen Fehler, und die Jobs `jobs.configure` und `jobs.createSite` nehmen die MariaDB des Charts mit dem Passwort aus `mariadb-sts.rootPassword`. Eine neuere Version des Charts kann Werte umbenennen, deshalb steht die Version im Befehl.

- **Image:** `image.repository` und `image.tag` gelten für alle Pods und Jobs des Charts, die Frappe ausführen.
- **Speicher:** Das Chart legt für `sites` ein Volume mit `ReadWriteMany` an (`persistence.worker`), denn Backend, Worker, Scheduler und Websocket teilen es. Ohne `persistence.worker.storageClass` bricht `helm` mit einem Fehler ab, außer `persistence.worker.existingClaim` nennt ein vorhandenes Volume. Die Storage Class muss `ReadWriteMany` können; das README des Charts nennt Möglichkeiten und lässt auf einem Cluster mit nur einem Knoten auch `ReadWriteOnce` unter `persistence.worker.accessModes` zu.
- **Datenbank:** Ohne weitere Werte legt das Chart keine Datenbank an. `mariadb-sts` startet MariaDB als StatefulSet des Charts, mit einem eigenen Volume aus der Standard-Storage-Class des Clusters, sofern `mariadb-sts.persistence.storageClass` keine andere nennt. Statt der Vorgabe `mariadb:10.6` des Charts nimmt das Beispiel MariaDB 11.8 mit den Einstellungen des Site-Tests, darunter `innodb-snapshot-isolation=OFF`. `myCnf` ersetzt die Vorgabe des Charts ganz, deshalb stehen dort alle Zeilen. Eine MariaDB außerhalb des Charts braucht dieselben Einstellungen. Für sie stehen statt `mariadb-sts` diese Werte in der Datei, dazu ein vorher angelegtes Secret mit dem Root-Passwort:

  ```yaml
  dbHost: mariadb.example.com
  dbPort: 3306
  dbRootUser: root
  dbExistingSecret: erpnext-db-root
  dbExistingSecretPasswordKey: password
  ```

- **Apps** stehen unter `jobs.createSite.installApps` in der Reihenfolge von `apps.json` und mit den Namen, die bench kennt, also `pdf_on_submit` statt `erpnext_pdf-on-submit`; zuletzt kommt `erp_germany`, die App dieses Repositories, die in ERPNext zeigt, dass die Site mit ERP-Germany läuft, siehe [Apps](apps.md#erp-germany). banking ist im Image, wird aber nur installiert, wo man EBICS-Anbindungen und SEPA-Zahlungsaufträge will: Dafür kommt `banking` an seiner Stelle nach `pdf_on_submit` in die Liste, oder man installiert es später, siehe [Apps](apps.md#banking). Frappe CRM ist ebenso im Image, wird aber nur installiert, wo man es will: Dafür kommt `crm` an seiner Stelle nach `insights` in die Liste, oder man installiert es später, siehe [Apps](apps.md#crm). Ebenso Versandbote, Kanzleibote und Automatisierungsbote, die im Aufbau und nicht für eine Site mit echten Daten gedacht sind: `versandbote` nach `forderungsbote`, `kanzleibote` nach `versandbote`, `automatisierungsbote` nach `kanzleibote`, siehe [Apps](apps.md#versandbote), [Apps](apps.md#kanzleibote) und [Apps](apps.md#automatisierungsbote). Statt `adminPassword` kann `adminExistingSecret` auf ein vorhandenes Secret zeigen.
- **Chromium:** Anders als das Beispiel für docker compose setzt das Chart `chromium_path` nicht. Ohne den Eintrag lädt Frappe beim ersten PDF mit dem Generator „chrome“, der Vorgabe der Druckeinstellungen, in jedem Pod, der ein PDF erzeugt, ein eigenes Chromium aus dem Internet, siehe [Architektur](architektur.md#chromium). Weil `common_site_config.json` im Volume `sites` liegt, reicht es, den Eintrag einmal zu setzen: `kubectl --namespace erpnext exec deploy/frappe-bench-erpnext-gunicorn -- bench set-config -g chromium_path /usr/lib/chromium/chromium-headless-shell`.
- **Flow:** Der Flow-Server startet im Pod von gunicorn, aber die Worker erreichen ihn nicht; was das heißt, steht unter [Flow-Server auf Kubernetes](#flow-server-auf-kubernetes).
- **Migration und Sicherung** laufen als Jobs des Charts. `jobs.migrate` mit `siteName` schaltet den Wartungsmodus ein, führt `bench migrate` aus und schaltet ihn wieder aus, auch wenn die Migration fehlschlägt: Die drei Befehle stehen mit `;` hintereinander, und der Job endet mit dem Ergebnis des letzten. Ob die Migration gelungen ist, zeigt deshalb nur das Log des Jobs. `jobs.backup` mit `siteName` und `withFiles` legt eine Sicherung im Volume `sites` an.
- Alle Werte nennt das [README des Charts](https://github.com/frappe/helm/blob/main/erpnext/README.md), ihre Vorgaben stehen in seiner [values.yaml](https://github.com/frappe/helm/blob/main/erpnext/values.yaml).

Ein volles Tag mit `pullPolicy: IfNotPresent` hält die Pods auf der Version, die eingetragen ist. Bewegliche Tags führen mit `Always` beim nächsten Neustart eines Pods zu einer neuen Version ohne Migration.

## Volumes

| Volume | Inhalt | Sichern |
|---|---|---|
| `sites` | alle Sites mit `site_config.json`, öffentlichen und privaten Dateien und Sicherungen unter `<site>/private/backups`, dazu `common_site_config.json` und `apps.txt` | ja |
| `db-data` | die Datenbanken von MariaDB | ja, über `bench backup` oder einen Dump |
| `logs` | Logdateien der Bench | nach Bedarf |
| `redis-queue-data` | Daten der Queue | nein |
| `flow-server` | Socket und PID-Datei des Flow-Servers, die `backend`, die Worker und `scheduler` teilen | nein |

`site_config.json` enthält das Passwort der Datenbank der Site und den Schlüssel `encryption_key`. Mit ihm verschlüsselt Frappe gespeicherte Passwörter, etwa die von E-Mail-Konten. Geht der Schlüssel verloren, lassen sich diese Passwörter nicht mehr entschlüsseln. Behandle das Volume `sites` und jede Sicherung deshalb wie ein Geheimnis.

Steuerbote legt die Laufzeit von ERiC, wenn sie eingerichtet ist, unter `sites/eric` ab, also ebenfalls im Volume `sites`. `bench backup` sichert sie nicht mit, denn sie liegt außerhalb jeder Site, siehe [Apps](apps.md#steuerbote).

## Sicherungen

```bash
docker compose exec backend bench --site <site> backup --with-files
```

`bench backup` schreibt nach `sites/<site>/private/backups/` vier Dateien: die Datenbank (`…-database.sql.gz`), die öffentlichen und die privaten Dateien (`…-files.tar`, `…-private-files.tar`) und die Konfiguration der Site (`…-site_config_backup.json`). Jeder Dateiname beginnt mit Zeitstempel und Site-Name, im Namen mit Unterstrichen statt Punkten, etwa `20261118_120000-erp_localhost-database.sql.gz`. Ohne `--with-files` entstehen nur Datenbank und Konfiguration. `--site all` sichert alle Sites, `--compress` packt die Dateien als `.tgz`. Mit „Backups verschlüsseln“ in den Systemeinstellungen verschlüsselt Frappe die Sicherungen mit gpg, das im Image enthalten ist; der Schlüssel steht dann ebenfalls in `site_config.json`.

Die Sicherungen liegen im selben Volume wie die Site. Erst eine Kopie an einem anderen Ort schützt vor dem Verlust des Volumes:

```bash
docker compose cp backend:/home/frappe/frappe-bench/sites/<site>/private/backups ./backups
```

Wiederherstellen in eine bestehende Site, hier `erp.localhost` mit einer Sicherung im Volume:

```bash
docker compose exec backend bench --site erp.localhost restore \
  /home/frappe/frappe-bench/sites/erp.localhost/private/backups/20261118_120000-erp_localhost-database.sql.gz \
  --with-public-files /home/frappe/frappe-bench/sites/erp.localhost/private/backups/20261118_120000-erp_localhost-files.tar \
  --with-private-files /home/frappe/frappe-bench/sites/erp.localhost/private/backups/20261118_120000-erp_localhost-private-files.tar
```

`restore` fragt nach dem Root-Passwort der Datenbank. bench führt seine Befehle im Verzeichnis `sites` aus, deshalb stehen die Pfade oben vollständig da. Kommt die Sicherung von einer anderen Installation, gehört der `encryption_key` aus `…-site_config_backup.json` in die `site_config.json` der Site, sonst bleiben die gespeicherten Passwörter unlesbar.

## Updates

Ein Update ist ein Wechsel des Image-Tags. Die Daten bleiben in den Volumes, `bench migrate` bringt danach die Datenbank auf den Stand der neuen Apps.

1. **Lesen**, was sich ändert: den Abschnitt im [Changelog](../CHANGELOG.md), die Release-Notes des Releases und bei neuen Versionen von ERPNext oder den Apps deren Release-Notes.
2. **Sichern:** `docker compose exec backend bench --site <site> backup --with-files` und die Sicherung aus dem Volume kopieren, siehe oben.
3. **Wartungsmodus einschalten:** `docker compose exec backend bench --site <site> set-maintenance-mode on`. Die Site lässt dann nur noch Lesen zu und lehnt Änderungen ab, und der Scheduler lässt sie aus. Soll sie gar keine Anfragen annehmen wie vor Frappe v16.61.0, setzt `bench --site <site> set-config -p allow_reads_during_maintenance 0` das (`frappe/app.py`).
4. **Neues Tag eintragen** unter `x-erpnext` in `compose.yaml`, dann:

   ```bash
   docker compose pull
   docker compose up -d
   ```

5. **Migrieren:** `docker compose exec backend bench --site <site> migrate`, bei mehreren Sites `--site all`.
6. **Cache leeren:** `docker compose exec backend bench --site <site> clear-cache`, sobald alle Dienste aus dem neuen Image laufen. Der Cache in Redis, den alle Dienste teilen, kann noch die Namen der Asset-Bündel des alten Images enthalten. Der PDF-Generator auf Chromium-Basis meldet dann „Attempted Unauthorized File Access in PDF Generator“, und dem PDF fehlt das Druck-Stylesheet von Frappe.
7. **Wartungsmodus ausschalten:** `docker compose exec backend bench --site <site> set-maintenance-mode off`.

Schlägt die Migration fehl, bleibt der Wartungsmodus an. Das Log von `bench migrate` nennt den Patch, der gescheitert ist.

**Neue App aus dem Image installieren:** `bench --site <site> install-app <app>` nimmt nur Apps, die in `sites/apps.txt` stehen, und diese Datei liegt im Volume `sites`, nicht im Image. Nach dem Update auf ein Image mit einer neuen App nennt sie die App erst, wenn sie neu geschrieben ist. Das Beispiel für docker compose schreibt sie bei jedem `docker compose up` im Dienst `configurator`, das Helm-Chart im Job `jobs.configure`, solange er eingeschaltet ist. Wo dieser Job abgeschaltet ist, meldet bench `App <app> not in apps.txt`; dann vorher in einem Pod des Backends im Verzeichnis des Bench `ls -1 apps > sites/apps.txt` ausführen, wie es der Job tut.

**Forderungsbote vor dem ersten `bench migrate` installieren (ab 16.64.1-5).** Die Aktualisierung von Briefbote übergibt die SEPA-Mandate, die Gläubiger-Identifikationsnummer und die Basiszinssätze einmalig an Forderungsbote. Hat die Site SEPA-Mandate und fehlt Forderungsbote, bricht sie ab, und die Daten bleiben unverändert. Auf einer bestehenden Site also nach dem Wechsel auf das neue Tag und vor Schritt 5 `bench --site <site> install-app forderungsbote` ausführen, siehe [Apps](apps.md#forderungsbote); Forderungsbote braucht Frappe ab 16.63.0 und ERPNext ab 16.64.1, die das Image mitbringt. Auf einer neuen Site installiert `create-site` es.

**banking ist nicht mehr vorinstalliert.** Das Image enthält banking weiter, aber die Beispiele installieren die App nicht mehr mit der Site, sondern nur noch, wo man sie will, wie Frappe CRM, siehe [Apps](apps.md#banking). Eine bestehende Site behält, was sie installiert hat: Ein Update des Image-Tags entfernt banking nicht, und `bench migrate` wartet es weiter. Wer die App nicht braucht, entfernt sie mit `bench --site <site> uninstall-app banking`, nach einer Sicherung. Damit gehen ihre eigenen Datensätze verloren, also die EBICS-Benutzer und -Anfragen, die SEPA-Zahlungsaufträge und SEPA-Zahlungen, die Abgleichregeln, die Bankenzuordnungen und die Bankeneinstellungen; die Banktransaktionen, Bankkonten und Belege von ERPNext bleiben, ebenso die Banktransaktionen, die Bankbote geliefert hat. Das Entfernen nimmt auch die Prüfungen weg, die banking an Bankkonto und Banktransaktion hängt.

**Zurück zur vorigen Version** geht es nur mit der Sicherung aus Schritt 2. `bench migrate` ändert die Datenbank, und die Patches von Frappe und den Apps laufen nur vorwärts: Das vorige Tag allein läuft nicht sicher auf einer migrierten Datenbank. Also das vorige Tag eintragen, `docker compose up -d` und die Site aus der Sicherung wiederherstellen.

Auf Kubernetes gilt dieselbe Reihenfolge: Sicherung über `jobs.backup`, neues `image.tag`, dann `jobs.migrate`. Während der Rollout Pods beider Images gleichzeitig laufen lässt, zeigen die Namen der Asset-Bündel im gemeinsamen Cache auf die Dateien des einen oder des anderen Images; in dieser Zeit keine Belege anlegen oder drucken. Laufen alle Pods aus dem neuen Image, einmal `bench --site <site> clear-cache` in einem davon ausführen, etwa `kubectl --namespace erpnext exec deploy/frappe-bench-erpnext-gunicorn -- bench --site <site> clear-cache`. Anders als oben bleibt der Wartungsmodus nach einer fehlgeschlagenen Migration nicht an: `jobs.migrate` schaltet ihn in jedem Fall aus, und nur das Log des Jobs zeigt, ob `bench migrate` durchgelaufen ist, siehe [Auf Kubernetes](#auf-kubernetes).

## Die App erp_germany auf einer bestehenden Site

Ab 16.61.0-29 enthält das Image die App `erp_germany`, die in ERPNext den Arbeitsbereich „ERP-Germany“ mit der Version des Images und den Apps der Site zeigt, siehe [Apps](apps.md#erp-germany). Neue Sites aus den Beispielen bekommen sie mit. Eine Site, die vorher angelegt wurde, bekommt sie nicht durch das Update allein, denn `bench migrate` installiert keine neue App. Nach dem Update wie oben:

```bash
docker compose exec backend bench --site <site> install-app erp_germany
docker compose exec backend bench --site <site> migrate
```

Danach lädt man den Desk im Browser neu; der Eintrag „ERP-Germany“ steht in der Leiste. Meldet bench `App erp_germany not in apps.txt`, ist `sites/apps.txt` noch die alte, siehe **Neue App aus dem Image installieren** unter [Updates](#updates). Auf Kubernetes laufen dieselben Befehle in einem Pod des Backends, etwa `kubectl --namespace erpnext exec deploy/frappe-bench-erpnext-gunicorn -- bench --site <site> install-app erp_germany`, danach `jobs.migrate`.

Die App legt keine Daten an und ändert keine Belege. `bench --site <site> uninstall-app erp_germany` entfernt sie wieder mit Arbeitsbereich, Seitenleiste, Eintrag in der Leiste und ihren beiden Blöcken.

## Scheduler und Worker

- **Scheduler.** Der Dienst `scheduler` (`bench schedule`) startet die geplanten Jobs aller Sites. Davon hängen etwa Versand und Abruf von E-Mails ab, ebenso die Wartezeit der Bestätigung der USt-IdNr. nach einer Änderung des Partners in Steuerbote (ein Eintrag alle fünf Minuten) und die regelmäßige Prüfung der USt-IdNr. in erpnext_germany: Der Scheduler legt die Prüfungen an, die Abfrage bei VIES läuft dann als Hintergrundjob in der Queue `long`. Der Einrichtungsassistent schaltet den Scheduler einer Site ein. Den Zustand zeigt `docker compose exec backend bench --site <site> scheduler status`.
- **Worker.** Hintergrundjobs laufen in den Diensten `queue-short` und `queue-long`. Lange Jobs, etwa die Übermittlung von Steuerbote und die Prüfung der USt-IdNr. bei VIES, laufen in der Queue `long`, im Beispiel also nur im Dienst `queue-long`. Fehlen die Worker, bleiben Hintergrundjobs liegen, etwa PDFs von PDF on Submit, die im Hintergrund entstehen sollen. `docker compose exec backend bench --site <site> show-pending-jobs` zeigt, was wartet.
- Mehr Last verteilt sich auf zusätzliche Worker: `docker compose up -d --scale queue-short=2`.

## Flow-Server

Frappe bringt ab v16.60.0 Flow mit, ein Modul für Agenten mit Chat, Werkzeugen und Triggern. Frappe spricht dafür mit einem eigenen Dienst je Bench, dem Flow-Server (`bench flow-server`), und zwar nur über den Unix-Socket `/home/frappe/frappe-bench/flow-server/flow.sock` (`DaemonClient.for_site` in `frappe/flow/daemon/client.py`, `socket_path` in `frappe/flow/daemon/lifecycle.py`). Ohne laufenden Flow-Server antwortet Flow mit „flow server unreachable“.

**Start.** Das Image startet den Flow-Server im Container des Webservers, also wenn der Befehl `gunicorn` oder `start.sh` ist, wie im Dienst `backend` und im Pod von gunicorn des Helm-Charts. Nach jedem Neustart des Containers läuft er wieder, ohne dass jemand etwas tun muss. Dafür sorgt `image/erp-germany-entrypoint.sh`, das `entrypoint.sh` von frappe_docker nach dem Verlinken der Assets aufruft:

- Es startet zuerst den Webserver, dann daneben `bench flow-server serve` mit `FLOW_SERVER_MANAGER=supervisor`, so wie Frappe es in seiner `pyproject.toml` für einen Prozessmanager festlegt (`frappe_command = ["flow-server", "serve"]` mit `FLOW_SERVER_MANAGER = "supervisor"`; `serve` in `frappe/flow/daemon/lifecycle.py`). Der Webserver wartet nicht auf den Flow-Server.
- Vor dem ersten Start wartet es, bis `sites/common_site_config.json` `db_host` und `redis_queue` nennt. Diese Einträge schreiben der Dienst `configurator` oder der Job `jobs.configure` des Charts, unter Umständen erst nach dem Start des Webservers.
- Endet der Flow-Server, startet es ihn wieder: nach 1 Sekunde, dann nach jeweils doppelt so langer Pause bis höchstens 60 Sekunden; nach einem Lauf von mindestens 60 Sekunden beginnt die Pause wieder bei 1 Sekunde. Ein Flow-Server, der nicht startet, hält den Webserver nicht auf und beendet ihn nicht.
- Im Log des Containers stehen eine Zeile `flow-server keeper: …` je Start und Ende und die Ausgabe des Flow-Servers selbst: `docker compose logs backend`.
- Beim Stoppen (`docker stop`, SIGTERM von Kubernetes) gibt es das Signal an gunicorn weiter und beendet zugleich den Flow-Server, nach 5 Sekunden notfalls hart. Der Container endet mit dem Exit-Status von gunicorn, also wie bisher. Endet gunicorn von selbst, endet auch der Container.

**Warum das Skript PID 1 ist und nicht gunicorn.** Der Master von gunicorn hält jeden Kindprozess, der endet, für einen seiner Worker und beendet den Webserver, wenn einer mit Status 3 oder 4 endet (`Arbiter.reap_workers` in gunicorn 23.0.0). Als PID 1 erbt er außerdem jeden verwaisten Prozess des Containers. Liefe der Flow-Server neben einem gunicorn als PID 1, könnte jeder Prozess, der so endet, den Webserver mitnehmen. Deshalb bleibt das Skript PID 1: bash räumt beendete Prozesse ab, ohne ihnen eine Bedeutung zu geben, gunicorn hat nur seine Worker als Kinder, und das Skript reicht SIGTERM, SIGINT, SIGQUIT, SIGHUP, SIGUSR1, SIGUSR2, SIGWINCH, SIGTTIN und SIGTTOU an gunicorn weiter. Die Proben des Helm-Charts prüfen Port 8000 und sehen davon nichts.

**Überwachter Modus.** Beim ersten Start schreibt `bench flow-server serve` `flow_server_manager: supervisor` in `common_site_config.json`. Von da an startet Frappe auf der ganzen Bench keinen Flow-Server mehr selbst: `bench migrate` in einem anderen Container lässt ihn in Ruhe (`after_migrate` und `_restart_if_needed` in `frappe/flow/daemon/lifecycle.py`), und `bench flow-server stop` und `restart` lehnen ab und verweisen auf einen Prozessmanager, den es im Image nicht gibt (`frappe/flow/commands/__init__.py`). Den Zustand zeigt `docker compose exec backend bench flow-server status`, etwa „flow server running on /home/frappe/frappe-bench/flow-server/flow.sock · sites: erp.localhost“. Neu starten, etwa damit er neue Erweiterungen lädt, geht so: `docker compose exec backend sh -c 'kill "$(cat flow-server/daemon.pid)"'`; das Image startet ihn nach einer Sekunde wieder.

**Abschalten.** `ERP_GERMANY_FLOW_SERVER: "off"` in der Umgebung des Webservers schaltet den Start ab; der Container verhält sich dann wie ohne diese Funktion, mit gunicorn als PID 1. Vorgabe ist `on`, jeder andere Wert schaltet ebenfalls ab und steht als Warnung im Log. Auf Kubernetes gehört der Eintrag unter `worker.gunicorn.envVars`. Der überwachte Modus bleibt danach in `common_site_config.json` stehen: Frappe startet keinen Flow-Server selbst, Flow meldet „flow server unreachable“, und `bench flow-server start` wartet 30 Sekunden auf einen Prozessmanager (`ensure_running` in `frappe/flow/daemon/lifecycle.py`). Zurück zur Vorgabe von Frappe geht es mit `docker compose exec backend bench set-config -g flow_server_manager local` (`supervised` in `frappe/flow/daemon/lifecycle.py` kennt `local` und `supervisor`, ohne Eintrag gilt `local`). Dann startet Frappe den Flow-Server wieder selbst, etwa bei `bench migrate` oder `bench flow-server start`, und zwar in dem Container, in dem der Befehl läuft; mit diesem Container endet er auch.

**Mit docker compose.** Im Beispiel hängt das Volume `flow-server` in `backend`, `queue-short`, `queue-long` und `scheduler` unter `/home/frappe/frappe-bench/flow-server`. So erreichen auch die Worker den Socket, und Flow ist auf einem Rechner vollständig. Der Flow-Server legt den Socket mit den Rechten 0600 für den Benutzer `frappe` (UID 1000) an; alle Dienste des Beispiels laufen als dieser Benutzer. Ein Dienst, der unter einer anderen UID läuft, erreicht ihn nicht. Es darf nur einen Dienst `backend` je Volume `flow-server` geben: Ein zweiter Flow-Server startet nicht, solange der erste antwortet, und sein Container versucht es mit wachsender Pause weiter. `create-site` hängt das Volume nicht ein. Läuft der Flow-Server schon, wenn `bench new-site` die Site anlegt, wartet `after_install` 30 Sekunden auf ihn und meldet dann „flow server not running: flow server did not become ready under supervisor“; die Site bekommt ihr Geheimnis `flow_server_secret` trotzdem, und Flow funktioniert danach.

### Flow-Server auf Kubernetes

Mit dem Helm-Chart startet der Flow-Server im Pod von gunicorn genauso, denn das Chart setzt für seine Container nur `args` und lässt den Entrypoint des Images stehen. Die Pods des Charts hängen aber nur die Volumes `sites` und `logs` ein, und das Chart kann keine weiteren dazunehmen. Den Socket sieht deshalb nur der Pod von gunicorn.

- **Es geht:** der Chat von Flow und alles, was der Webserver selbst mit dem Flow-Server bespricht, etwa Sitzungen anlegen, Nachrichten schicken und den Verlauf lesen (die Endpunkte in `frappe/flow/api/api.py`, `frappe/flow/lib/session.py`, `frappe/flow/doctype/flow_session/flow_session.py`), dazu die Rückrufe des Flow-Servers an den Webserver über `http://127.0.0.1:8000` im selben Pod (`callback_url` in `frappe/flow/daemon/lifecycle.py`). Werkzeuge, die nicht im Hintergrund laufen, führt der Webserver im Rückruf selbst aus (`_dispatch` in `frappe/flow/daemon/callback.py`).
- **Es geht nicht:** alles, was Frappe aus einem Worker an den Flow-Server schickt. Ein Werkzeug, das im Hintergrund läuft, reiht der Webserver in die Queue `long` ein (`_enqueue` in `frappe/flow/daemon/callback.py`), und der Worker meldet sein Ergebnis über `DaemonClient.for_site()` an den Flow-Server (`run_background_tool` und `_deliver` ebenda). Ein Trigger von Flow, nach Zeitplan oder bei einem Ereignis eines Dokuments, reiht einen Job ein (`dispatch_scheduled` und `dispatch` in `frappe/flow/triggers/triggers.py`), und der Worker legt in `fire` über `FlowAgent.run` und `new_session` eine Sitzung beim Flow-Server an (`frappe/flow/doctype/flow_agent/flow_agent.py`, `frappe/flow/lib/session.py`). Im Pod eines Workers gibt es den Socket nicht, und diese Aufrufe scheitern mit „flow server unreachable“ (`DaemonDown` in `frappe/flow/daemon/client.py`). Ein Hintergrund-Werkzeug liefert dann kein Ergebnis, und die Sitzung wartet bis zum Ende der Frist, die der Webserver beim Einreihen nennt; ein Trigger startet keine Sitzung, und der Job schlägt fehl.
- **Mehrere Pods von gunicorn** hätten je einen eigenen Flow-Server mit denselben Daten im Volume `sites` (`sites/flow-server`). Das ist nicht geprüft; für Flow bleibt `worker.gunicorn.replicaCount` bei 1, der Vorgabe des Charts.

Eine Verbindung zwischen den Pods baut das Image nicht. Hintergrund-Werkzeuge und Trigger von Flow gehen deshalb nur, wo Webserver und Worker das Verzeichnis `flow-server` teilen, wie im Beispiel für docker compose.

**Geprüft** ist, dass der Flow-Server läuft, antwortet und neu startet, nicht der Chat selbst: Der braucht einen Schlüssel eines Anbieters von Sprachmodellen. Der Site-Test prüft mit docker compose, dass `bench flow-server status` im Container von gunicorn den laufenden Flow-Server mit der Site meldet und `common_site_config.json` den überwachten Modus nennt, dass er nach einem `kill` wiederkommt, dass ein Ende des Flow-Servers oder verwaister Prozesse mit Status 3 oder 4 den Webserver nicht beendet und keine Zombies bleiben, dass ein Worker ihn über das Volume `flow-server` als die Site erreicht, dass `bench migrate` in einem anderen Container durchläuft und ihn stehen lässt, dass `docker stop` den Container mit Status 0 beendet und er nach dem Start wieder läuft, und dass mit `ERP_GERMANY_FLOW_SERVER=off` gunicorn allein als PID 1 läuft, siehe [Entwicklung](entwicklung.md#lokaler-build-und-site-test).

## Reverse Proxy

Der Dienst `frontend` spricht nur HTTP. Für den Betrieb im Netz gehört ein Reverse Proxy mit TLS davor, etwa Caddy, Traefik oder nginx. Das Image richtet sich dabei nach diesen Umgebungsvariablen des Dienstes `frontend` (`nginx-entrypoint.sh` aus frappe_docker):

| Variable | Vorgabe | Bedeutung |
|---|---|---|
| `FRAPPE_SITE_NAME_HEADER` | `$host` | welche Site eine Anfrage bekommt; das Beispiel setzt den Namen der einen Site, damit sie unter jedem Hostnamen antwortet |
| `UPSTREAM_REAL_IP_ADDRESS` | `127.0.0.1` | Adresse des Reverse Proxy, dem nginx die Client-Adresse glaubt |
| `UPSTREAM_REAL_IP_HEADER` | `X-Forwarded-For` | Header mit der Client-Adresse |
| `UPSTREAM_REAL_IP_RECURSIVE` | `off` | `on`, wenn mehrere Proxys hintereinander stehen |
| `PROXY_READ_TIMEOUT` | `120` | Sekunden, die nginx auf das Backend wartet |
| `CLIENT_MAX_BODY_SIZE` | `50m` | größte Anfrage, also auch der größte Upload |
| `NGINX_LISTEN_PORT` | `8080` | Port von nginx im Container |

Der Reverse Proxy

- leitet alle Anfragen an Port 8080 des Dienstes `frontend` weiter,
- reicht den Header `Host` unverändert durch, wenn `FRAPPE_SITE_NAME_HEADER` auf `$host` steht,
- setzt `X-Forwarded-For` und `X-Forwarded-Proto: https`, damit Frappe die Client-Adresse und HTTPS erkennt,
- lässt unter `/socket.io` WebSocket-Verbindungen durch (Header `Upgrade` und `Connection`).

Damit Links in E-Mails die öffentliche Adresse tragen, gehört sie in die Konfiguration der Site: `docker compose exec backend bench --site <site> set-config host_name https://erp.example.com`.

Läuft der Reverse Proxy auf demselben Rechner, veröffentlicht `frontend` seinen Port besser nur lokal, also `127.0.0.1:8080:8080` statt `8080:8080` unter `ports`.
