#!/usr/bin/env bash
# Prove an image: create a site with every app of apps.json and the app erp_germany of this repository and serve it
# through gunicorn and nginx.
#
#   tests/site/run.sh IMAGE        for example tests/site/run.sh erp-germany:local
#
# MariaDB, Redis and the containers of IMAGE come from compose.yaml next to this script. Every container and
# volume of the test is removed when it ends, and it fails after 30 minutes.
set -euo pipefail

readonly TIME_LIMIT=30m
readonly SITE=test.localhost

if [[ $# -ne 1 || -z "$1" ]]; then
	echo "usage: tests/site/run.sh IMAGE" >&2
	exit 1
fi
for tool in docker jq timeout; do
	if ! command -v "$tool" >/dev/null; then
		echo "tests/site/run.sh needs $tool" >&2
		exit 1
	fi
done

if [[ -z "${SITE_TEST_UNDER_TIME_LIMIT:-}" ]]; then
	export SITE_TEST_UNDER_TIME_LIMIT=1
	exec timeout --kill-after=1m "$TIME_LIMIT" "$BASH" "$0" "$@"
fi

readonly image=$1
here=$(cd "$(dirname "$0")" && pwd)
apps_json="$here/../../apps.json"
app_init="$here/../../erp_germany/__init__.py"
export SITE_TEST_IMAGE="$image"
compose=(docker compose --file "$here/compose.yaml" --ansi never --progress plain)

step() {
	printf '\n==> %s\n' "$*"
}

fail() {
	printf '\nsite test failed: %s\n' "$*" >&2
	exit 1
}

# A command in a one-off container of the image, after its entrypoint has linked the assets.
in_bench() {
	"${compose[@]}" run --rm --no-deps --quiet-pull -T bench "$@"
}

# The entrypoint prints a line of its own, so commands whose output is parsed skip it.
bench_output() {
	"${compose[@]}" run --rm --no-deps --quiet-pull -T --entrypoint bench bench "$@"
}

# Run a Python function on the site with bench execute; it must return a PDF. bench prints the bytes it
# returns as a JSON list of numbers on its last line, and a failure exits nonzero with the traceback.
expect_pdf() {
	local function=$1 output pdf
	output=$(bench_output --site "$SITE" execute "$@") || fail "$function raised an error"
	pdf=$(tail -n 1 <<<"$output")
	if [[ $(jq -r '.[0:5] | implode' <<<"$pdf" 2>/dev/null) != "%PDF-" ]]; then
		fail "$function returned no PDF"
	fi
	echo "$function returned a PDF of $(jq length <<<"$pdf") bytes"
}

# Ask a url from inside a running service until it answers, for up to two minutes.
wait_for() {
	local service=$1 url=$2 answer
	shift 2
	for _ in {1..60}; do
		if answer=$("${compose[@]}" exec -T "$service" curl -fsS "$@" "$url" 2>/dev/null); then
			printf '%s\n' "$answer"
			return 0
		fi
		sleep 2
	done
	fail "$service did not answer $url within two minutes"
}

cleanup() {
	local status=$?
	trap - EXIT
	if [[ $status -ne 0 ]]; then
		step "last logs of the services"
		"${compose[@]}" logs --no-color --tail 100 || true
	fi
	step "removing the containers and volumes"
	"${compose[@]}" down --volumes --remove-orphans || true
	if [[ $status -eq 0 ]]; then
		printf '\nsite test passed: %s\n' "$image"
	fi
	exit "$status"
}

trap cleanup EXIT
trap 'echo "site test interrupted" >&2; exit 130' INT
trap 'echo "site test stopped, the time limit is $TIME_LIMIT" >&2; exit 143' TERM

# The version an app carries for its pin: the tag v0.18.0 and the branch release/0.18.0 of a release in preparation both
# stand for 0.18.0. Any other branch has no version to compare, and the checks that need one fail.
pinned_version() {
	case "$1" in
	v[0-9]*) echo "${1#v}" ;;
	release/[0-9]*) echo "${1#release/}" ;;
	esac
}

step "apps of $image against apps.json"
mapfile -t pinned < <(jq -r '.[] | "\(.url) \(.branch)"' "$apps_json")
# The module names bench installs are not always the repository names, and apps.txt does not always keep
# the order of apps.json, so the names and the tags come from the manifest bench writes, in the order in
# which it fetched the apps.
manifest=$(docker run --rm --quiet --entrypoint cat "$image" sites/apps.json)
mapfile -t names < <(jq -r 'to_entries | sort_by(.value.idx) | .[].key' <<<"$manifest")
# The app erp_germany comes from this repository, which is the app, not from apps.json, after every other app.
if [[ ${#names[@]} -ne $((${#pinned[@]} + 2)) || "${names[0]}" != frappe || "${names[-1]}" != erp_germany ]]; then
	fail "the image has the apps ${names[*]}, apps.json lists ${#pinned[@]} apps besides frappe and erp_germany"
fi
# Every pinned tag must have been built once; two apps may share a tag, so each match is used up.
mapfile -t built < <(jq -r 'to_entries | sort_by(.value.idx) | .[1:] | .[] | "\(.key) \(.value.resolution.branch // "unknown")"' <<<"$manifest")
for pin in "${pinned[@]}"; do
	read -r url tag <<<"$pin"
	found=""
	for index in "${!built[@]}"; do
		read -r name branch <<<"${built[index]}"
		if [[ "$branch" == "$tag" ]]; then
			found=$name
			unset 'built[index]'
			break
		fi
	done
	if [[ -z "$found" ]]; then
		fail "no app of the image was built from $tag of $url; the image has ${built[*]}"
	fi
	printf '  %-16s %-10s %s\n' "$found" "$tag" "$url"
done
# Briefbote hands the SEPA mandates over to Forderungsbote when it migrates, so Forderungsbote is installed before it.
position() {
	local index
	for index in "${!names[@]}"; do
		[[ "${names[index]}" == "$1" ]] && echo "$index" && return
	done
}
if [[ -n "$(position briefbote)" ]]; then
	[[ -n "$(position forderungsbote)" && "$(position forderungsbote)" -lt "$(position briefbote)" ]] ||
		fail "forderungsbote does not come before briefbote in ${names[*]}"
fi
app_version=$(sed -n 's/^__version__ = "\(.*\)"$/\1/p' "$app_init")
built_version=$(jq -r '.erp_germany.version' <<<"$manifest")
[[ -n "$app_version" && "$built_version" == "$app_version" ]] ||
	fail "the image has erp_germany $built_version, erp_germany/__init__.py has ${app_version:-no version}"
printf '  %-16s %-10s %s\n' erp_germany "$app_version" "the root of this repository"
# Of the repository, only the app goes into the image: its pyproject.toml and its package, nothing of the tools, tests,
# docs or workflows next to them.
app_files=$(docker run --rm --quiet --entrypoint ls "$image" -A apps/erp_germany | tr '\n' ' ')
[[ "$app_files" == "erp_germany pyproject.toml " ]] ||
	fail "apps/erp_germany of the image holds $app_files, not only the package erp_germany and pyproject.toml"
printf '  %-16s %s\n' apps/erp_germany "$app_files"

step "Ghostscript for the PDF/A-3 invoices of eu_einvoice"
docker run --rm --quiet --entrypoint gs "$image" --version
profiles=$(docker run --rm --quiet --entrypoint find "$image" -L /usr/share/ghostscript -name srgb.icc)
if [[ -z "$profiles" ]]; then
	fail "Ghostscript has no srgb.icc profile, which eu_einvoice needs for PDF/A-3"
fi

# bench installs the Python packages of each app on top of those of the apps before it, so a later app can move a
# package that an earlier one pinned, such as sqlglot, which Frappe pulls in through sql_metadata and Insights pins.
step "Python environment: the installed packages agree with each other"
docker run --rm --quiet --entrypoint env/bin/python "$image" -m pip check ||
	fail "the Python packages of the image conflict with each other"
docker run --rm --quiet --entrypoint env/bin/python "$image" -c \
	'import importlib.metadata as m; print("sqlglot", m.version("sqlglot"))'

step "starting MariaDB and Redis"
"${compose[@]}" down --volumes --remove-orphans >/dev/null 2>&1 || true
"${compose[@]}" up --detach --quiet-pull --wait --wait-timeout 180 db redis

step "configuring common_site_config.json"
in_bench bench set-config -g db_host db
in_bench bench set-config -g redis_cache redis://redis:6379
in_bench bench set-config -g redis_queue redis://redis:6379
in_bench bench set-config -g redis_socketio redis://redis:6379
# As in examples/compose.yaml: without chromium_path, Frappe downloads a Chromium of its own for the first PDF
# and the test would prove that download instead of the Chromium of the image.
in_bench bench set-config -g chromium_path /usr/lib/chromium/chromium-headless-shell

step "creating $SITE with ${names[*]:1}"
install=()
for name in "${names[@]:1}"; do
	install+=(--install-app "$name")
done
# The passwords are set in compose.yaml and expanded inside the container.
# shellcheck disable=SC2016
new_site='exec bench new-site "$@" --db-root-password "$DB_ROOT_PASSWORD" --admin-password "$ADMIN_PASSWORD"'
in_bench bash -c "$new_site" new-site "$SITE" \
	--mariadb-user-host-login-scope=% --db-root-username root "${install[@]}"

step "apps installed on $SITE"
installed=$(bench_output --site "$SITE" list-apps --format json | sed -n '/^{/,$p')
jq -r --arg site "$SITE" '.[$site] | join(" ")' <<<"$installed"
for name in "${names[@]}"; do
	if ! jq -e --arg site "$SITE" --arg app "$name" '.[$site] | index($app)' <<<"$installed" >/dev/null; then
		fail "$name is not installed on $SITE"
	fi
done

# Briefbote adds its print format Geschäftsbrief only where erpnext_germany brings the Business Letter, which the
# image always does; its own check says whether the site holds every such optional part.
if [[ " ${names[*]} " == *" briefbote "* ]] && in_bench test -f apps/briefbote/briefbote/tests/optional_parts.py; then
	step "Briefbote: the print format Geschäftsbrief and its menu entries for the Business Letter of erpnext_germany"
	optional=$(bench_output --site "$SITE" execute briefbote.tests.optional_parts.check --kwargs "{'expected': True}" 2>&1) ||
		fail "the site lacks the optional parts of Briefbote for erpnext_germany: $optional"
	echo "the site has the print format Geschäftsbrief and its menu entries"
fi

# Insights imports the workbooks that the apps ship as <app>/<module>/insights_workbook/<name>/<name>.json, such as
# the dashboards of ERPNext and HRMS, after its installation and after every migrate; a workbook that fails to import
# only lands in the error log, so each one has to be on the site.
if [[ " ${names[*]} " == *" insights "* ]]; then
	step "Insights: the workbooks the apps ship are on $SITE"
	# shellcheck disable=SC2016 # expanded by the shell inside the container
	shipped=$(docker run --rm --quiet --entrypoint sh "$image" -c '
		for file in apps/*/*/*/insights_workbook/*/*.json; do
			[ -f "$file" ] || continue
			stem=$(basename "$(dirname "$file")")
			[ "$(basename "$file" .json)" = "$stem" ] && jq -r .name "$file"
		done
		true
	' | jq -R . | jq -cs .)
	[[ "$shipped" != "[]" ]] || fail "no app of the image ships an Insights workbook; the search has gone stale"
	workbooks=$(bench_output --site "$SITE" execute frappe.get_all --args '["Insights Workbook"]' \
		--kwargs '{"filters": {"is_standard": 1}, "pluck": "name"}' | tail -n 1)
	missing=$(jq -c --argjson shipped "$shipped" '$shipped - .' <<<"$workbooks") ||
		fail "the standard workbooks of Insights could not be read: $workbooks"
	[[ "$missing" == "[]" ]] || fail "Insights did not import the shipped workbooks $missing"
	echo "the site has the shipped workbooks $(jq -r 'join(" ")' <<<"$shipped")"
fi

# Bankbote gives its role rights on Bank Transaction and Bank Account through Frappe's permission API on install and
# on every migrate, as rules in Custom DocPerm; its own DocType Bank Statement holds the rights of the role as
# standard permissions. A fresh site must hold exactly these rights, and the ping of its API the pinned version. Its
# second module brings the page of the reconciliation workbench and the DocTypes of its settings.
# bench execute prints a string it returns without its quotes.
if [[ " ${names[*]} " == *" bankbote "* ]]; then
	step "Bankbote: its DocTypes, the reconciliation workbench, the ping of its API and the role Bankbote with its rights"
	exists=$(bench_output --site "$SITE" execute frappe.db.exists --args '["DocType", "Bank Statement"]' | tail -n 1)
	[[ "$exists" == "Bank Statement" ]] || fail "$SITE has no DocType Bank Statement: $exists"
	echo "$SITE has the DocType Bank Statement"
	for doctype in "Reconciliation Settings" "Reconciliation Discount Account"; do
		exists=$(bench_output --site "$SITE" execute frappe.db.exists --args "[\"DocType\", \"$doctype\"]" | tail -n 1)
		[[ "$exists" == "$doctype" ]] || fail "$SITE has no DocType $doctype: $exists"
		echo "$SITE has the DocType $doctype"
	done
	page=$(bench_output --site "$SITE" execute frappe.db.exists --args '["Page", "reconciliation-workbench"]' | tail -n 1)
	[[ "$page" == reconciliation-workbench ]] || fail "$SITE has no page reconciliation-workbench: $page"
	echo "$SITE has the page reconciliation-workbench"
	release=$(jq -r '.[] | select(.url == "https://github.com/encircle360-oss/bankbote") | .branch' "$apps_json")
	ping=$(bench_output --site "$SITE" execute bankbote.api.ping | tail -n 1)
	jq -e --arg version "$(pinned_version "$release")" '.app == "bankbote" and .version == $version' <<<"$ping" >/dev/null ||
		fail "bankbote.api.ping answered $ping, not the version of the pinned tag $release"
	jq -e '(.bank_transaction_fields | index("bankbote_end_to_end_id")) != null and (.bank_transaction_fields | index("bankbote_paypal_bank_reference_id")) != null' <<<"$ping" >/dev/null ||
		fail "bankbote.api.ping names no structured fields of Bank Transaction: $ping"
	echo "bankbote.api.ping answers $ping"
	role=$(bench_output --site "$SITE" execute frappe.db.exists --args '["Role", "Bankbote"]' | tail -n 1)
	[[ "$role" == Bankbote ]] || fail "$SITE has no role Bankbote: $role"
	# The rights of the role per DocType, in the order of the flags of a rule.
	rights_of_bankbote() {
		bench_output --site "$SITE" execute frappe.get_all --args "[\"$1\"]" \
			--kwargs '{"filters": {"role": "Bankbote"}, "fields": ["*"]}' | tail -n 1 |
			jq -c '[.[] | . as $rule | {key: .parent, value: [("select", "read", "write", "create", "delete",
				"submit", "cancel", "amend", "report", "export", "import", "share", "print", "email")
				| select($rule[.] == 1)]}] | from_entries'
	}
	standard=$(rights_of_bankbote DocPerm) || fail "the standard permissions of the role Bankbote could not be read"
	[[ "$standard" == '{"Bank Statement":["read","create"]}' ]] ||
		fail "the role Bankbote has the standard permissions $standard, not read and create on Bank Statement"
	echo "the role Bankbote has the standard permissions $standard"
	custom=$(rights_of_bankbote "Custom DocPerm") || fail "the rules of the role Bankbote could not be read"
	expected='{"Bank Account":["read"],"Bank Transaction":["read","create","submit"]}'
	[[ $(jq -cS . <<<"$custom") == "$expected" ]] ||
		fail "the role Bankbote has the rules $custom in Custom DocPerm, not $expected"
	echo "the role Bankbote has the rules $custom in Custom DocPerm"
fi

# Forderungsbote, Versandbote and Kanzleibote make their DocTypes on install; each must be installed in the version of
# its pin.
for app_check in "forderungsbote|SEPA Mandate" "versandbote|Dispatch Rule" "kanzleibote|Handover"; do
	app=${app_check%%|*}
	doctype=${app_check#*|}
	if [[ " ${names[*]} " == *" $app "* ]]; then
		step "${app^}: its version and the DocType $doctype"
		release=$(jq -r --arg url "https://github.com/encircle360-oss/$app" '.[] | select(.url == $url) | .branch' "$apps_json")
		# bench execute prints a string it returns without its quotes.
		version=$(bench_output --site "$SITE" execute frappe.db.get_value \
			--args "[\"Installed Application\", {\"app_name\": \"$app\"}, \"app_version\"]" | tail -n 1)
		[[ "$version" == "$(pinned_version "$release")" ]] ||
			fail "$SITE has $app in the version $version, not the one of the pin $release"
		exists=$(bench_output --site "$SITE" execute frappe.db.exists --args "[\"DocType\", \"$doctype\"]" | tail -n 1)
		[[ "$exists" == "$doctype" ]] || fail "$SITE has no DocType $doctype: $exists"
		echo "$SITE has $app $version with the DocType $doctype"
	fi
done

# Automatisierungsbote makes the DocTypes, the Script Reports, the print format and the workspace of its module, its
# three roles and the custom field automation_decision on Journal Entry, Payment Entry and Purchase Invoice on install and on every
# migrate (automatisierungsbote/install.py). The app is optional, so the test removes it again at its end.
readonly AUTOMATISIERUNGSBOTE_DOCTYPES='["Automation Company Settings","Automation Decision","Automation Decision Check","Automation Rule","Automation Rule Condition","Bank Posting Settings","Bank Posting Stop Counterparty"]'
readonly AUTOMATISIERUNGSBOTE_REPORTS='["Automatic Postings by Month","Open Money in Transit","Rule Register","Shadow Comparison"]'
readonly AUTOMATISIERUNGSBOTE_PRINT_FORMATS='["Rule Sheet"]'
readonly AUTOMATISIERUNGSBOTE_ROLES='["Automatisierungsbote","Automatisierungsbote Manager","Automatisierungsbote Reviewer"]'
readonly AUTOMATISIERUNGSBOTE_FIELDS='["Journal Entry","Payment Entry","Purchase Invoice"]'

# The sorted values of a field of the documents that match the filters, as a JSON list. bench execute prints nothing
# for an empty list, and only a failure of bench is an error.
sorted_values() {
	local output
	output=$(bench_output --site "$SITE" execute frappe.get_all --args "[\"$1\"]" \
		--kwargs "{\"filters\": $2, \"pluck\": \"$3\"}") || return 1
	output=$(sed -n '/^\[/p' <<<"$output" | tail -n 1)
	jq -c sort <<<"${output:-[]}"
}

# What a site holds of Automatisierungsbote, one list per line: DocTypes, reports, print formats, roles, workspaces and
# the DocTypes that carry its custom field.
automatisierungsbote_parts() {
	sorted_values DocType '{"module": "Automatisierungsbote"}' name &&
		sorted_values Report '{"module": "Automatisierungsbote"}' name &&
		sorted_values "Print Format" '{"module": "Automatisierungsbote"}' name &&
		sorted_values Role '{"name": ["in", ["Automatisierungsbote", "Automatisierungsbote Manager", "Automatisierungsbote Reviewer"]]}' name &&
		sorted_values Workspace '{"name": "Automatisierungsbote"}' name &&
		sorted_values "Custom Field" '{"fieldname": "automation_decision"}' dt
}

if [[ " ${names[*]} " == *" automatisierungsbote "* ]]; then
	step "Automatisierungsbote: its version, DocTypes, reports, print format, roles, workspace and the field automation_decision"
	release=$(jq -r '.[] | select(.url == "https://github.com/encircle360-oss/automatisierungsbote") | .branch' "$apps_json")
	# bench execute prints a string it returns without its quotes.
	version=$(bench_output --site "$SITE" execute frappe.db.get_value \
		--args '["Installed Application", {"app_name": "automatisierungsbote"}, "app_version"]' | tail -n 1)
	[[ "$version" == "$(pinned_version "$release")" ]] ||
		fail "$SITE has Automatisierungsbote in the version $version, not the one of the pinned tag $release"
	echo "$SITE has Automatisierungsbote $(pinned_version "$release")"
	parts=$(automatisierungsbote_parts) || fail "the parts of Automatisierungsbote on $SITE could not be read"
	expected=$(printf '%s\n' "$AUTOMATISIERUNGSBOTE_DOCTYPES" "$AUTOMATISIERUNGSBOTE_REPORTS" \
		"$AUTOMATISIERUNGSBOTE_PRINT_FORMATS" "$AUTOMATISIERUNGSBOTE_ROLES" '["Automatisierungsbote"]' \
		"$AUTOMATISIERUNGSBOTE_FIELDS")
	[[ "$parts" == "$expected" ]] ||
		fail "$SITE holds of Automatisierungsbote the DocTypes, reports, print formats, roles, workspace and fields $parts, not $expected"
	printf '%s\n' "$parts"
fi

# The app erp_germany shows the version of the image, the label that the Containerfile also hands to it, the apps of the
# site and the way to the workspaces of the messengers; its checks run on the site, after the installation and again
# after two migrations, which must leave its workspace, blocks, sidebar and entry on the rail as they are.
image_version=$(docker image inspect --format '{{ index .Config.Labels "org.opencontainers.image.version" }}' "$image")
image_version=${image_version#v}
erp_germany_checks() {
	local output
	output=$(bench_output --site "$SITE" execute erp_germany.tests.site_checks.run \
		--kwargs "{\"version\": \"$image_version\"}" 2>&1) ||
		fail "the workspace ERP-Germany on $SITE is not as it should be $1: $output"
	echo "$1: $(tail -n 1 <<<"$output")"
}

step "ERP-Germany: the workspace with the version $image_version, its blocks, sidebar, rail entry and icons"
erp_germany_checks "after the installation"
for run in 1 2; do
	migrate=$(in_bench bench --site "$SITE" migrate 2>&1) || fail "bench migrate $run failed: $migrate"
done
erp_germany_checks "after two migrations"

# The legal and tax identity on Company: its fields and child tables, erpnext_germany's register fields used as they
# are, the check before saving and the functions the other apps call (erp_germany/tests/site_identity.py).
step "ERP-Germany: the legal and tax identity of a company"
identity=$(bench_output --site "$SITE" execute erp_germany.tests.site_identity.run 2>&1) ||
	fail "the legal and tax identity on $SITE is not as it should be: $identity"
tail -n 1 <<<"$identity"

# Document numbering per company: DOCPREFIX, the Document Naming Rules of the Document Numbering Settings, the counter
# of a deleted draft and the customer numbers within a range (erp_germany/tests/site_numbering.py).
step "ERP-Germany: document numbering per company and customer numbers"
numbering=$(bench_output --site "$SITE" execute erp_germany.tests.site_numbering.run 2>&1) ||
	fail "the document numbering on $SITE is not as it should be: $numbering"
tail -n 1 <<<"$numbering"

step "making $SITE the default site"
in_bench bench use "$SITE"

# Frappe 16 prints with the generator of the print format, else with the one of the print settings: chrome
# on a new site, wkhtmltopdf where an operator chose it. Each has a binary of its own per platform.
step "PDF with wkhtmltopdf, page numbers in the footer"
expect_pdf frappe.utils.pdf.get_pdf \
	--args '["<h1>PDF test</h1>", {"footer-center": "Page [page] of [topage]"}]'

step "PDF with Chromium, the default generator of the print settings"
expect_pdf frappe.get_print \
	--kwargs '{"doctype": "User", "name": "Administrator", "as_pdf": True, "pdf_generator": "chrome"}'

# The default site serves bench and Socket.IO; gunicorn takes the site of a request from its Host header.
step "backend: gunicorn, the default command of the image"
"${compose[@]}" up --detach --no-deps backend
pong=$(wait_for backend http://localhost:8000/api/method/ping -H "Host: $SITE")
echo "$pong"
[[ "$pong" == *'"pong"'* ]] || fail "the backend answered the ping with $pong"
login=$("${compose[@]}" exec -T backend curl -fsS -H "Host: $SITE" http://localhost:8000/login)
grep -qi '<html' <<<"$login" || fail "the login page of the backend is no HTML"
echo "the login page is HTML"

# The backend runs Frappe's Flow server next to gunicorn (image/erp-germany-entrypoint.sh): the script stays PID 1, keeps
# bench flow-server serve running and leaves supervised mode recorded in common_site_config.json, so that no other
# process starts a Flow server of its own (frappe/flow/daemon/lifecycle.py). Only the reachability and the life cycle
# of the Flow server are checked; a chat needs a model provider.
flow_server_status() {
	"${compose[@]}" exec -T "$1" bench flow-server status 2>/dev/null
}

# Wait until the Flow server answers in a running service, for up to a minute.
wait_for_flow_server() {
	local service=$1 status=""
	for _ in {1..30}; do
		status=$(flow_server_status "$service") || status=""
		if [[ "$status" == "flow server running on "* ]]; then
			printf '%s\n' "$status"
			return 0
		fi
		sleep 2
	done
	fail "the Flow server does not answer in $service within a minute: $status"
}

# The process of the Flow server in the backend; empty while the keeper restarts it.
flow_server_pid() {
	"${compose[@]}" exec -T backend cat flow-server/daemon.pid 2>/dev/null || true
}

# Wait for the Flow server to run under a new process after the one given has ended.
wait_for_new_flow_server() {
	local old=$1 pid
	for _ in {1..60}; do
		pid=$(flow_server_pid)
		if [[ -n "$pid" && "$pid" != "$old" ]] && wait_for_flow_server backend >/dev/null; then
			echo "the Flow server runs again as process $pid"
			return 0
		fi
		sleep 1
	done
	fail "the keeper did not start the Flow server again after process $old ended"
}

# Wait for the line of the keeper about an exit with the given status, beyond those already in the log.
wait_for_flow_server_exit() {
	local code=$1 seen=$2
	for _ in {1..60}; do
		if (($("${compose[@]}" logs --no-color backend | grep -c "the Flow server exited with status $code,") > seen)); then
			return 0
		fi
		sleep 1
	done
	fail "the keeper did not report an exit of the Flow server with status $code"
}

exits_logged() {
	"${compose[@]}" logs --no-color backend | grep -c "the Flow server exited with status $1," || true
}

expect_backend_answers() {
	local pong
	[[ -n $("${compose[@]}" ps --status running --quiet backend) ]] || fail "the backend stopped: $1"
	pong=$("${compose[@]}" exec -T backend curl -fsS -H "Host: $SITE" http://localhost:8000/api/method/ping) ||
		fail "the backend does not answer: $1"
	[[ "$pong" == *'"pong"'* ]] || fail "the backend answered the ping with $pong: $1"
}

# The command lines of the processes of a service, without the shell that lists them.
processes() {
	# shellcheck disable=SC2016 # expanded by the shell inside the container
	"${compose[@]}" exec -T "$1" sh -c 'for process in /proc/[0-9]*; do
		[ "$process" = "/proc/$$" ] && continue
		tr "\0" " " <"$process/cmdline" 2>/dev/null && echo
	done'
}

step "Flow server: started next to gunicorn, supervised, for $SITE"
pid1=$("${compose[@]}" exec -T backend sh -c 'tr "\0" " " </proc/1/cmdline')
[[ "$pid1" == "bash /usr/local/bin/erp-germany-entrypoint.sh start.sh"* ]] ||
	fail "PID 1 of the backend is $pid1, not erp-germany-entrypoint.sh"
echo "PID 1 of the backend is $pid1"
status=$(wait_for_flow_server backend)
echo "$status"
[[ "$status" == *"sites: $SITE" ]] || fail "the Flow server does not serve $SITE: $status"
manager=$("${compose[@]}" exec -T backend jq -r '.flow_server_manager // empty' sites/common_site_config.json)
[[ "$manager" == supervisor ]] || fail "common_site_config.json has flow_server_manager ${manager:-unset}, not supervisor"
echo "common_site_config.json has flow_server_manager supervisor"

step "Flow server: the keeper starts it again after it was killed"
pid=$(flow_server_pid)
[[ -n "$pid" ]] || fail "the backend has no flow-server/daemon.pid"
# The image has no kill program, only the one built into the shell.
"${compose[@]}" exec -T backend sh -c "kill -KILL $pid"
wait_for_new_flow_server "$pid"

# gunicorn stops the web server when any child of its master exits with status 3 or 4, so neither the Flow server
# nor an orphan of the container, both of which PID 1 reaps, may be a child of gunicorn. The stub takes the place of
# the Flow server for one start each and exits with the status.
step "Flow server: exits with status 3 and 4 leave the web server running"
for code in 3 4; do
	seen=$(exits_logged "$code")
	pid=$(flow_server_pid)
	"${compose[@]}" exec -T backend sh -c "mv env/bin/flow env/bin/flow.site-test &&
		printf '#!/bin/sh\nexit $code\n' >env/bin/flow && chmod 755 env/bin/flow && kill -KILL $pid"
	wait_for_flow_server_exit "$code" "$seen"
	"${compose[@]}" exec -T backend mv -f env/bin/flow.site-test env/bin/flow
	echo "the Flow server exited with status $code"
	expect_backend_answers "after the Flow server exited with status $code"
	wait_for_new_flow_server "$pid"
done
"${compose[@]}" exec -d backend sh -c '(sleep 1; exit 3) & (sleep 1; exit 4) & exit 0'
sleep 3
expect_backend_answers "after two orphans exited with status 3 and 4"
echo "the backend answers after two orphans exited with status 3 and 4"
# shellcheck disable=SC2016 # expanded by the shell inside the container
zombies=$("${compose[@]}" exec -T backend sh -c 'for stat in /proc/[0-9]*/stat; do
	[ "$(cut -d " " -f 3 "$stat" 2>/dev/null)" = Z ] && echo "$stat"; done; true')
[[ -z "$zombies" ]] || fail "the backend has zombies: $zombies"
echo "the backend has no zombies"

step "Flow server: a worker reaches it through the volume flow-server"
"${compose[@]}" up --detach --no-deps queue
wait_for_flow_server queue
socket=$("${compose[@]}" exec -T queue stat -c '%a %U' flow-server/flow.sock)
echo "the socket has mode and owner $socket"
healthy=$("${compose[@]}" exec -T queue bench --site "$SITE" execute frappe.flow.daemon.lifecycle.healthy | tail -n 1)
[[ "$healthy" == true ]] || fail "the Flow server is not healthy for the worker: $healthy"
echo "frappe.flow.daemon.lifecycle.healthy answers $healthy in the worker"
# Deleting a session the Flow server does not know is answered with 404 only once the secret of the site is accepted,
# which _delete_server_session takes for success.
deleted=$("${compose[@]}" exec -T queue bench --site "$SITE" execute \
	frappe.flow.doctype.flow_session.flow_session._delete_server_session --args '["site-test-no-session"]' 2>&1) ||
	fail "the worker cannot call the Flow server as $SITE: $deleted"
echo "the worker calls the Flow server as $SITE with the secret of the site"
"${compose[@]}" rm --stop --force queue

step "Flow server: bench migrate in another container leaves it alone"
pid=$(flow_server_pid)
migrate=$(in_bench bench --site "$SITE" migrate 2>&1) || fail "bench migrate failed: $migrate"
if grep -q "flow server not running" <<<"$migrate"; then
	fail "bench migrate reported the Flow server: $(grep "flow server" <<<"$migrate")"
fi
[[ "$(flow_server_pid)" == "$pid" ]] || fail "bench migrate replaced the Flow server of the backend"
wait_for_flow_server backend

step "Flow server: docker stop ends the backend gracefully, and it comes back after a start"
started=$SECONDS
"${compose[@]}" stop backend
stopped=$((SECONDS - started))
code=$(docker inspect --format '{{.State.ExitCode}}' "$("${compose[@]}" ps --all --quiet backend)")
[[ "$code" == 0 ]] || fail "the backend ended with status $code after docker stop, not 0"
echo "the backend ended with status 0 after $stopped s"
"${compose[@]}" start backend
wait_for backend http://localhost:8000/api/method/ping -H "Host: $SITE" >/dev/null
wait_for_flow_server backend

step "Flow server: ERP_GERMANY_FLOW_SERVER=off starts gunicorn alone"
"${compose[@]}" up --detach --no-deps backend-flow-off
wait_for backend-flow-off http://localhost:8000/api/method/ping -H "Host: $SITE" >/dev/null
pid1=$("${compose[@]}" exec -T backend-flow-off sh -c 'tr "\0" " " </proc/1/cmdline')
[[ "$pid1" == */env/bin/gunicorn\ * ]] || fail "PID 1 of the backend with the switch off is $pid1, not gunicorn"
echo "PID 1 is $pid1"
if processes backend-flow-off | grep -q "/env/bin/flow serve"; then
	fail "the backend with the switch off runs a Flow server"
fi
echo "no Flow server runs"
"${compose[@]}" rm --stop --force backend-flow-off

# Engine.IO answers the opening request of a client with its session before any authentication.
step "socketio: node socketio.js on the Node.js packages left after the build"
"${compose[@]}" up --detach --no-deps socketio
handshake=$(wait_for socketio "http://localhost:9000/socket.io/?EIO=4&transport=polling" -H "Host: $SITE")
echo "$handshake"
[[ "$handshake" == '0{"sid":'* ]] || fail "Socket.IO answered the handshake with $handshake"

# Socket.IO loads <app>/realtime/handlers.js only for an authenticated connection, inside a try/catch that merely
# warns, so a handler that lost a package would fail silently; loading each one directly fails loudly instead.
step "socketio: the realtime handlers of every app load"
# shellcheck disable=SC2016 # expanded by the shell inside the container
docker run --rm --quiet --entrypoint sh --workdir /home/frappe/frappe-bench/apps "$image" -c '
	found=0
	for handlers in */realtime/handlers.js; do
		[ -f "$handlers" ] || continue
		found=1
		node -e "require(process.argv[1])" "$PWD/$handlers" || exit 1
		echo "$handlers loads"
	done
	[ "$found" = 1 ] || echo "no app has realtime handlers"
' || fail "the realtime handlers of an app do not load"

step "frontend: nginx in front of the backend"
"${compose[@]}" up --detach --no-deps frontend
pong=$(wait_for frontend http://localhost:8080/api/method/ping -H "Host: $SITE")
echo "$pong"
[[ "$pong" == *'"pong"'* ]] || fail "the frontend answered the ping with $pong"
bundle=$("${compose[@]}" exec -T frontend jq -r '[.[]][0]' /home/frappe/frappe-bench/assets/assets.json)
"${compose[@]}" exec -T frontend curl -fsS -o /dev/null -H "Host: $SITE" "http://localhost:8080$bundle" ||
	fail "nginx does not serve the asset $bundle"
echo "nginx serves $bundle"
handshake=$("${compose[@]}" exec -T frontend curl -fsS -H "Host: $SITE" \
	"http://localhost:8080/socket.io/?EIO=4&transport=polling")
[[ "$handshake" == '0{"sid":'* ]] || fail "nginx does not pass /socket.io/ to Socket.IO: $handshake"
echo "nginx passes /socket.io/ to Socket.IO"

# Insights draws its dashboards and charts on desk pages as islands, and the standard dashboards of ERPNext and HRMS
# open in them. Its build skips the islands without failing when it does not find the island toolchain of Frappe, so
# each has to be in assets.json and answer through nginx.
if [[ " ${names[*]} " == *" insights "* ]]; then
	step "frontend: the desk islands of Insights"
	for island in insights.dashboard.island.js insights.chart.island.js; do
		# shellcheck disable=SC2016 # $island is a variable of jq
		path=$("${compose[@]}" exec -T frontend jq -r --arg island "$island" '.[$island] // empty' \
			/home/frappe/frappe-bench/assets/assets.json)
		[[ -n "$path" ]] || fail "assets.json has no $island; Insights was built without its desk islands"
		"${compose[@]}" exec -T frontend curl -fsS -o /dev/null -H "Host: $SITE" "http://localhost:8080$path" ||
			fail "nginx does not serve $island at $path"
		echo "nginx serves $island at $path"
	done
fi

# The desk loads some libraries at run time from node_modules, such as qz-tray for printing; the build stage
# keeps exactly those, so every such path in the built bundles has to answer.
step "frontend: the libraries the browser loads from node_modules"
# The character class leaves out the quotes, backticks, $, { and } of template literals, which name no file.
# shellcheck disable=SC2016 # $ is a literal character of the pattern
mapfile -t libraries < <("${compose[@]}" exec -T frontend sh -c \
	'grep -rhoE "/?assets/[a-z0-9_]+/node_modules/[^\"'"'"' )\`\${},]+\.(js|css)" /home/frappe/frappe-bench/assets/*/dist' |
	sed 's#^/*#/#' | sort -u)
[[ ${#libraries[@]} -gt 0 ]] || fail "the built bundles name no library under node_modules; the search has gone stale"
for library in "${libraries[@]}"; do
	"${compose[@]}" exec -T frontend curl -fsS -o /dev/null -H "Host: $SITE" "http://localhost:8080$library" ||
		fail "nginx does not serve $library"
	echo "nginx serves $library"
done

# Some bundles name only a directory and add the file at run time, such as ace-builds for the code editor and
# occt-import-js for 3D models, so the file search above misses them; each named directory has to be there.
# shellcheck disable=SC2016 # $ is a literal character of the pattern
mapfile -t directories < <("${compose[@]}" exec -T frontend sh -c \
	'grep -rhoE "/?assets/[a-z0-9_]+/node_modules/[^\"'"'"' )\`\${},]+/" /home/frappe/frappe-bench/assets/*/dist' |
	sed 's#^/*#/#' | sort -u)
[[ ${#directories[@]} -gt 0 ]] || fail "the built bundles name no directory under node_modules; the search has gone stale"
for directory in "${directories[@]}"; do
	"${compose[@]}" exec -T frontend test -d "/home/frappe/frappe-bench$directory" ||
		fail "the image lacks $directory"
	echo "the image has $directory"
done

# The desk loads the icons of every app and shows its logo on the apps screen from the paths the hooks of the app
# name, such as /assets/briefbote/images/briefbote-logo.svg; each has to answer through nginx.
step "frontend: the icons and logos the hooks of the apps name"
hook_values() {
	bench_output --site "$SITE" execute frappe.get_hooks --args "[\"$1\"]" | sed -n '/^\[/p' | tail -n 1
}
mapfile -t assets < <(
	hook_values app_include_icons | jq -r '.[]'
	hook_values add_to_apps_screen | jq -r '.[].logo // empty'
)
mapfile -t assets < <(printf '%s\n' "${assets[@]}" | grep '^/assets/' | sort -u)
[[ ${#assets[@]} -gt 0 ]] || fail "the hooks of the apps name no icon or logo under /assets; the search has gone stale"
for asset in "${assets[@]}"; do
	"${compose[@]}" exec -T frontend curl -fsS -o /dev/null -H "Host: $SITE" "http://localhost:8080$asset" ||
		fail "nginx does not serve $asset"
	echo "nginx serves $asset"
done

step "frontend: the pictures of the workspace ERP-Germany"
for picture in erp-germany-logo.svg boten-team.svg; do
	served=$("${compose[@]}" exec -T frontend curl -fsS -H "Host: $SITE" "http://localhost:8080/assets/erp_germany/images/$picture") ||
		fail "nginx does not serve /assets/erp_germany/images/$picture"
	[[ "$served" == "$(cat "$here/../../docs/bilder/$picture")" ]] ||
		fail "nginx serves another /assets/erp_germany/images/$picture than docs/bilder/$picture"
	echo "nginx serves /assets/erp_germany/images/$picture"
done

# Saving a Website Theme compiles its SCSS with node generate_bootstrap_theme.js, which needs sass and the
# packages the SCSS of the apps imports, such as Bootstrap; the build stage keeps them for this. The custom SCSS
# uses $primary, a variable of Bootstrap, so the stylesheet only compiles when the import of Bootstrap works.
step "Website Theme: a custom theme compiles and nginx serves it"
# shellcheck disable=SC2016 # $primary is SCSS, not a shell variable
theme=$(bench_output --site "$SITE" execute frappe.client.insert \
	--args '[{"doctype": "Website Theme", "theme": "Site Test", "custom": 1,
		"custom_scss": ".site-test { color: $primary; }"}]' 2>&1) ||
	fail "saving a Website Theme raised an error: $theme"
theme_url=$(tail -n 1 <<<"$theme" | jq -r '.theme_url // empty')
[[ "$theme_url" == /files/website_theme/*.css ]] || fail "the Website Theme has no compiled stylesheet: $theme"
stylesheet=$("${compose[@]}" exec -T frontend curl -fsS -H "Host: $SITE" "http://localhost:8080$theme_url") ||
	fail "nginx does not serve $theme_url"
[[ "$stylesheet" == *".site-test{color:"* ]] || fail "the stylesheet $theme_url lacks the rule of the custom SCSS"
echo "nginx serves $theme_url with the custom SCSS compiled against Bootstrap"

# What users print: ERPNext's own format of the Sales Invoice and every format of Briefbote and Steuerbote, downloaded
# through nginx with both generators, the way the print view does it; the formats of Briefbote also directly, with
# their fonts and the glyph advances of Chromium measured (tests/site/site_test_printouts.py). The seeds of the apps
# write the documents; the step comes after every other check of the site with all apps because they complete its
# setup. The service site is nginx
# under the name of the site on port 80, which wkhtmltopdf in the backend loads the print stylesheet from.
step "printouts: ERPNext, Briefbote and Steuerbote as PDF with wkhtmltopdf and Chromium"
"${compose[@]}" up --detach --no-deps site
wait_for site http://localhost:80/api/method/ping -H "Host: $SITE" >/dev/null
if [[ " ${names[*]} " == *" steuerbote "* ]]; then
	seed=$(bench_output --site "$SITE" execute steuerbote.tests.e2e.seed.run 2>&1) ||
		fail "the seed of Steuerbote could not be written: $seed"
fi
if [[ " ${names[*]} " == *" briefbote "* ]]; then
	documents=$(bench_output --site "$SITE" execute briefbote.tests.print_documents.run 2>&1) ||
		fail "the documents of the proof of Briefbote could not be written: $documents"
	# The documents of sales, dunning, payment and purchase, which Briefbote prints from v0.2.0 on, and of remittance,
	# goods and business letters from v0.3.0 on.
	for part in sales dunning payment purchase remittance goods letters; do
		in_bench test -f "apps/briefbote/briefbote/tests/print_documents_$part.py" || continue
		documents=$(bench_output --site "$SITE" execute "briefbote.tests.print_documents_$part.run" 2>&1) ||
			fail "the documents of the proof of Briefbote for $part could not be written: $documents"
	done
fi
"${compose[@]}" run --rm --no-deps --quiet-pull -T --entrypoint /home/frappe/frappe-bench/env/bin/python \
	--workdir /home/frappe/frappe-bench/sites --volume "$here:/opt/site-test:ro" \
	--env PYTHONPATH=/opt/site-test --env PYTHONDONTWRITEBYTECODE=1 \
	bench -m site_test_printouts "$SITE" "http://$SITE" || fail "a printout failed"

# banking is optional like Automatisierungsbote: the examples do not install it, and a site that has it may remove it.
# Its DocTypes (EBICS connections, SEPA payment orders, rules) go with it and so do its checks on Bank Account and Bank
# Transaction; the site must still migrate and serve, and the checks of the two own apps that work on the same bank
# rows, Bankbote and Automatisierungsbote, must pass without it.
readonly BANKING_DOCTYPES='["Bank Reconciliation Rule","Bank Reconciliation Tool Beta","Banking Reference Mapping","Banking Settings","EBICS Request","EBICS User","SEPA Payment","SEPA Payment Order","Voucher Matching Default"]'
if [[ " ${names[*]} " == *" banking "* ]]; then
	step "banking: uninstall-app and bench migrate leave a working site that Bankbote and Automatisierungsbote still pass"
	removed=$(in_bench bench --site "$SITE" uninstall-app banking --yes 2>&1) ||
		fail "bench uninstall-app banking failed: $removed"
	installed=$(bench_output --site "$SITE" list-apps --format json | sed -n '/^{/,$p')
	if jq -e --arg site "$SITE" '.[$site] | index("banking")' <<<"$installed" >/dev/null; then
		fail "banking is still installed on $SITE: $removed"
	fi
	left=$(bench_output --site "$SITE" execute frappe.db.count --args '["DocType", {"name": ["in", '"$BANKING_DOCTYPES"']}]' | tail -n 1)
	# bench execute prints nothing for a count of 0, so the count of all DocTypes is the control that the query works.
	all=$(bench_output --site "$SITE" execute frappe.db.count --args '["DocType"]' | tail -n 1)
	[[ "$all" =~ ^[1-9][0-9]*$ ]] || fail "the control count of the DocTypes of $SITE answered '$all'"
	[[ -z "$left" || "$left" == 0 ]] || fail "$SITE still holds $left DocTypes of banking"
	echo "$SITE holds no DocType of banking"
	migrate=$(in_bench bench --site "$SITE" migrate 2>&1) || fail "bench migrate after the removal of banking failed: $migrate"
	echo "bench migrate ran through"
	expect_backend_answers "after banking was removed"
	login=$("${compose[@]}" exec -T backend curl -fsS -H "Host: $SITE" http://localhost:8000/login) ||
		fail "the backend does not serve the login page after banking was removed"
	grep -qi '<html' <<<"$login" || fail "the login page is no HTML after banking was removed"
	echo "the backend answers the ping and serves the login page"
	if [[ " ${names[*]} " == *" bankbote "* ]]; then
		release=$(jq -r '.[] | select(.url == "https://github.com/encircle360-oss/bankbote") | .branch' "$apps_json")
		ping=$(bench_output --site "$SITE" execute bankbote.api.ping | tail -n 1)
		jq -e --arg version "$(pinned_version "$release")" '.app == "bankbote" and .version == $version' <<<"$ping" >/dev/null ||
			fail "bankbote.api.ping answered $ping after banking was removed, not the version of the pinned tag $release"
		page=$(bench_output --site "$SITE" execute frappe.db.exists --args '["Page", "reconciliation-workbench"]' | tail -n 1)
		[[ "$page" == reconciliation-workbench ]] || fail "$SITE has no page reconciliation-workbench after banking was removed: $page"
		echo "Bankbote answers the ping and has its reconciliation workbench without banking"
	fi
	if [[ " ${names[*]} " == *" automatisierungsbote "* ]]; then
		parts=$(automatisierungsbote_parts) || fail "the parts of Automatisierungsbote on $SITE could not be read"
		expected=$(printf '%s\n' "$AUTOMATISIERUNGSBOTE_DOCTYPES" "$AUTOMATISIERUNGSBOTE_REPORTS" \
			"$AUTOMATISIERUNGSBOTE_PRINT_FORMATS" "$AUTOMATISIERUNGSBOTE_ROLES" '["Automatisierungsbote"]' \
			"$AUTOMATISIERUNGSBOTE_FIELDS")
		[[ "$parts" == "$expected" ]] ||
			fail "$SITE holds of Automatisierungsbote $parts after banking was removed, not $expected"
		echo "Automatisierungsbote holds all its parts without banking"
	fi
fi

# Removing an optional app must leave a site that migrates and serves: Frappe drops the tables and the module of
# Automatisierungsbote with the reports, print formats and workspace linked to it, and the app removes its roles and its
# custom fields on Journal Entry, Payment Entry and Purchase Invoice.
if [[ " ${names[*]} " == *" automatisierungsbote "* ]]; then
	step "Automatisierungsbote: uninstall-app and bench migrate leave a working site"
	removed=$(in_bench bench --site "$SITE" uninstall-app automatisierungsbote --yes 2>&1) ||
		fail "bench uninstall-app automatisierungsbote failed: $removed"
	installed=$(bench_output --site "$SITE" list-apps --format json | sed -n '/^{/,$p')
	if jq -e --arg site "$SITE" '.[$site] | index("automatisierungsbote")' <<<"$installed" >/dev/null; then
		fail "Automatisierungsbote is still installed on $SITE: $removed"
	fi
	parts=$(automatisierungsbote_parts) || fail "the parts of Automatisierungsbote on $SITE could not be read"
	[[ "$parts" == $'[]\n[]\n[]\n[]\n[]\n[]' ]] ||
		fail "$SITE still holds DocTypes, reports, print formats, roles, workspace or fields of Automatisierungsbote: $parts"
	echo "$SITE holds no DocType, report, print format, role, workspace or field of Automatisierungsbote"
	migrate=$(in_bench bench --site "$SITE" migrate 2>&1) || fail "bench migrate after the removal failed: $migrate"
	echo "bench migrate ran through"
	expect_backend_answers "after Automatisierungsbote was removed"
	login=$("${compose[@]}" exec -T backend curl -fsS -H "Host: $SITE" http://localhost:8000/login) ||
		fail "the backend does not serve the login page after Automatisierungsbote was removed"
	grep -qi '<html' <<<"$login" || fail "the login page is no HTML after Automatisierungsbote was removed"
	echo "the backend answers the ping and serves the login page"
fi

# Removing Kanzleibote, which is optional, must leave a site that migrates and serves: Frappe drops the tables and the
# module with its workspace, and the app removes its roles and its scheduled job (kanzleibote/install.py).
kanzleibote_parts() {
	sorted_values DocType '{"module": "Kanzleibote"}' name &&
		sorted_values Role '{"name": ["like", "Kanzleibote %"]}' name &&
		sorted_values Workspace '{"name": "Kanzleibote"}' name &&
		sorted_values "Scheduled Job Type" '{"method": ["like", "kanzleibote.%"]}' name
}

if [[ " ${names[*]} " == *" kanzleibote "* ]]; then
	step "Kanzleibote: uninstall-app and bench migrate leave a working site"
	removed=$(in_bench bench --site "$SITE" uninstall-app kanzleibote --yes 2>&1) ||
		fail "bench uninstall-app kanzleibote failed: $removed"
	installed=$(bench_output --site "$SITE" list-apps --format json | sed -n '/^{/,$p')
	if jq -e --arg site "$SITE" '.[$site] | index("kanzleibote")' <<<"$installed" >/dev/null; then
		fail "Kanzleibote is still installed on $SITE: $removed"
	fi
	parts=$(kanzleibote_parts) || fail "the parts of Kanzleibote on $SITE could not be read"
	[[ "$parts" == $'[]\n[]\n[]\n[]' ]] ||
		fail "$SITE still holds DocTypes, roles, workspace or scheduled jobs of Kanzleibote: $parts"
	echo "$SITE holds no DocType, role, workspace or scheduled job of Kanzleibote"
	migrate=$(in_bench bench --site "$SITE" migrate 2>&1) || fail "bench migrate after the removal failed: $migrate"
	echo "bench migrate ran through"
	expect_backend_answers "after Kanzleibote was removed"
	login=$("${compose[@]}" exec -T backend curl -fsS -H "Host: $SITE" http://localhost:8000/login) ||
		fail "the backend does not serve the login page after Kanzleibote was removed"
	grep -qi '<html' <<<"$login" || fail "the login page is no HTML after Kanzleibote was removed"
	echo "the backend answers the ping and serves the login page"
fi

# The register fields of erpnext_germany: removing that app hands them back to erp_germany with their values, and
# installing it again maps each court written as text onto its list (erp_germany/tests/site_register.py).
if [[ " ${names[*]} " == *" erpnext_germany "* ]]; then
	step "ERP-Germany: the register fields when erpnext_germany goes and comes back"
	removed=$(in_bench bench --site "$SITE" uninstall-app erpnext_germany --yes 2>&1) ||
		fail "bench uninstall-app erpnext_germany failed: $removed"
	register=$(bench_output --site "$SITE" execute erp_germany.tests.site_register.after_removal 2>&1) ||
		fail "the register fields after removing erpnext_germany are not as they should be: $register"
	tail -n 1 <<<"$register"
	added=$(in_bench bench --site "$SITE" install-app erpnext_germany 2>&1) ||
		fail "bench install-app erpnext_germany failed: $added"
	register=$(bench_output --site "$SITE" execute erp_germany.tests.site_register.after_return 2>&1) ||
		fail "the register fields after installing erpnext_germany again are not as they should be: $register"
	tail -n 1 <<<"$register"
fi

# The German baseline changes rights and settings that the checks above rely on, so it comes after them: nothing applied on
# install, a preview with the day of the fiscal years, applying only the items switched on, the role that adds only
# deleting, and nothing left on a second run (erp_germany/tests/site_baseline.py).
step "ERP-Germany: the German baseline"
baseline=$(bench_output --site "$SITE" execute erp_germany.tests.site_baseline.run 2>&1) ||
	fail "the German baseline on $SITE is not as it should be: $baseline"
tail -n 1 <<<"$baseline"

# The seller's legal data in real e-invoices of eu_einvoice, in every profile it offers; it adds the test company, customer and
# item of eu_einvoice, so this comes last (erp_germany/tests/site_einvoice.py).
if [[ " ${names[*]} " == *" eu_einvoice "* ]]; then
	step "ERP-Germany: the seller's legal data in the e-invoices of eu_einvoice"
	einvoices=$(bench_output --site "$SITE" execute erp_germany.tests.site_einvoice.run 2>&1) ||
		fail "the e-invoices on $SITE are not as they should be: $einvoices"
	tail -n 1 <<<"$einvoices"
fi

# bench get-app installs the app from the root of this repository, as on a bench of one's own: in a container of the
# image with a sites folder of its own, the image's own copy of erp_germany goes, bench get-app takes a git clone of
# the checkout and its package is the one Python imports, while the tools and tests next to it are no importable names, a new site gets ERPNext only, and installing a stand-in for a sister app that declares
# required_apps = ["erp_germany"] installs erp_germany first; the identity and numbering checks of the app then run on
# that site.
# shellcheck disable=SC2016
plain_script='
set -euo pipefail
cd /home/frappe/frappe-bench
git config --global --add safe.directory "*"
for key in redis_cache redis_queue redis_socketio; do bench set-config -g "$key" redis://redis:6379 >/dev/null; done
bench set-config -g db_host db >/dev/null
env/bin/python -m pip uninstall --quiet --yes erp_germany
rm -rf apps/erp_germany
sed -i "/^erp_germany$/d" sites/apps.txt
jq "del(.erp_germany)" sites/apps.json >/tmp/apps.json && mv /tmp/apps.json sites/apps.json
git clone --quiet /mnt/checkout/erp-germany /tmp/repos/erp-germany
bench get-app --skip-assets /tmp/repos/erp-germany
(cd apps/erp_germany && test -f pyproject.toml && test -f erp_germany/hooks.py)
grep -qx erp_germany sites/apps.txt
env/bin/python - <<"PY"
import importlib.util
import erp_germany
assert erp_germany.__file__.startswith("/home/frappe/frappe-bench/apps/erp_germany/erp_germany/"), erp_germany.__file__
print("fetched erp_germany", erp_germany.__version__, erp_germany.__file__)
for name in ("erp_germany_tools", "tests", "docs", "examples", "image"):
	spec = importlib.util.find_spec(name)
	origin = (spec.origin or str(list(spec.submodule_search_locations or []))) if spec else ""
	assert "/apps/erp_germany/" not in origin, f"{name} resolves to the repository: {origin}"
print("not importable from the repository: erp_germany_tools, tests, docs, examples, image")
PY
mkdir -p apps/stand_in/stand_in/stand_in
printf "[project]\nname = \"stand_in\"\nversion = \"0.0.1\"\n" >apps/stand_in/pyproject.toml
printf "__version__ = \"0.0.1\"\n" >apps/stand_in/stand_in/__init__.py
printf "app_name = \"stand_in\"\napp_title = \"Stand In\"\napp_publisher = \"ERP-Germany site test\"\napp_description = \"A sister app that requires erp_germany\"\napp_license = \"Apache-2.0\"\nrequired_apps = [\"erp_germany\"]\n" >apps/stand_in/stand_in/hooks.py
printf "Stand In\n" >apps/stand_in/stand_in/modules.txt
printf "[pre_model_sync]\n\n[post_model_sync]\n" >apps/stand_in/stand_in/patches.txt
touch apps/stand_in/stand_in/stand_in/__init__.py
site_packages=$(env/bin/python -c "import sysconfig; print(sysconfig.get_paths()[\"purelib\"])")
echo /home/frappe/frappe-bench/apps/stand_in >"$site_packages/stand_in.pth"
if [ -n "$(tail -c 1 sites/apps.txt)" ]; then echo >>sites/apps.txt; fi
echo stand_in >>sites/apps.txt
bench new-site plain.localhost --mariadb-user-host-login-scope=% --db-root-username root \
	--db-root-password "$DB_ROOT_PASSWORD" --admin-password "$ADMIN_PASSWORD" --install-app erpnext >/dev/null
bench --site plain.localhost install-app stand_in
apps=$(bench --site plain.localhost list-apps --format json | sed -n "/^{/,\$p")
echo "apps on plain.localhost: $(jq -c ".[\"plain.localhost\"]" <<<"$apps")"
jq -e ".[\"plain.localhost\"] | (index(\"erp_germany\") != null and index(\"stand_in\") != null)" <<<"$apps" >/dev/null
bench --site plain.localhost execute erp_germany.tests.site_identity.run | tail -n 1 | cut -c1-200
bench --site plain.localhost execute erp_germany.tests.site_numbering.run | tail -n 1 | cut -c1-200
'
step "ERP-Germany: bench get-app installs the app from the repository root, and a sister app requires it"
plain=$("${compose[@]}" run --rm --no-deps --quiet-pull -T plain bash -c "$plain_script" 2>&1) ||
	fail "bench get-app of the repository root on a bench without erp_germany failed: $plain"
grep -E "^(fetched erp_germany|not importable from the repository|apps on plain.localhost)" <<<"$plain"
tail -n 2 <<<"$plain"
