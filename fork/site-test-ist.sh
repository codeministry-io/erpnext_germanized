#!/usr/bin/env bash
# Only in the fork codeministry-io/erpnext_germanized: prove the Ist-Versteuerung (section 20 UStG) in an image.
#
#   fork/site-test-ist.sh IMAGE
#
# A site of its own with every app of the image, on the services of tests/site/compose.yaml. fork/site_test_ist.py runs one
# company through Bankbote, ERP-Germany and Steuerbote together, which no test of a single app does; then the tests that
# Bankbote and Steuerbote bring for it run against the versions of the image. The test packages Frappe wants for them go into
# the throwaway container alone. Every container and volume is removed at the end.
set -euo pipefail

readonly SITE=ist.localhost
image=${1:?usage: fork/site-test-ist.sh IMAGE}
here=$(cd "$(dirname "$0")" && pwd)
export SITE_TEST_IMAGE="$image"
compose=(docker compose --project-name erp-germany-ist-test --file "$here/../tests/site/compose.yaml" --ansi never --progress plain)

cleanup() {
	local status=$?
	trap - EXIT
	if [[ $status -ne 0 ]]; then
		"${compose[@]}" logs --no-color --tail 60 || true
	fi
	"${compose[@]}" down --volumes --remove-orphans || true
	exit "$status"
}
trap cleanup EXIT

"${compose[@]}" up --detach --quiet-pull --wait --wait-timeout 180 db redis

# shellcheck disable=SC2016 # expanded by the shell inside the container
timeout --kill-after=1m 45m "${compose[@]}" run --rm --no-deps --quiet-pull -T --env SITE="$SITE" \
	--volume "$here:/opt/fork:ro" bench bash -c '
set -euo pipefail
bench set-config -g db_host db
for key in redis_cache redis_queue redis_socketio; do bench set-config -g "$key" redis://redis:6379; done
bench set-config -g chromium_path /usr/lib/chromium/chromium-headless-shell

echo "==> a site with every app of the image"
mapfile -t apps < <(jq -r "to_entries | sort_by(.value.idx) | .[1:] | .[].key" sites/apps.json)
bench new-site "$SITE" --mariadb-user-host-login-scope=% --db-root-username root \
	--db-root-password "$DB_ROOT_PASSWORD" --admin-password "$ADMIN_PASSWORD" "${apps[@]/#/--install-app=}"
installed=$(bench --site "$SITE" list-apps --format json | sed -n "/^{/,\$p")
for app in "${apps[@]}"; do
	jq -e --arg site "$SITE" --arg app "$app" ".[\$site] | index(\$app)" <<<"$installed" >/dev/null ||
		{ echo "$app is not installed on $SITE"; exit 1; }
done
echo "installed: ${apps[*]}"
bench --site "$SITE" migrate >/tmp/migrate.log 2>&1 || { cat /tmp/migrate.log; exit 1; }

echo "==> one company through Bankbote, ERP-Germany and Steuerbote"
(cd sites && PYTHONDONTWRITEBYTECODE=1 ../env/bin/python /opt/fork/site_test_ist.py "$SITE")

echo "==> the tests Bankbote and Steuerbote bring for the Ist-Versteuerung"
mapfile -t packages < <(env/bin/python - <<"PY"
import tomllib
for name, version in tomllib.load(open("apps/frappe/pyproject.toml", "rb"))["tool"]["bench"]["dev-dependencies"].items():
	if name in ("coverage", "freezegun", "hypothesis", "responses", "unittest-xml-reporting"):
		print(name + version)
PY
)
uv pip install --quiet --no-cache --python env/bin/python "${packages[@]}"
bench --site "$SITE" set-config allow_tests true
for module in \
	bankbote.tests.test_reconciliation_tax_regime_site \
	bankbote.tests.test_reconciliation_vat_share_site \
	steuerbote.tests.test_invoices_ist \
	steuerbote.tests.test_company_setup_ist \
	steuerbote.tests.test_ist_reads_only \
	steuerbote.steuerbote.doctype.vat_return.test_ist_cases \
	steuerbote.steuerbote.doctype.vat_return.test_ist_receipts \
	steuerbote.steuerbote.doctype.vat_return.test_ist_transfer \
	steuerbote.steuerbote.doctype.vat_return.test_ist_open_items; do
	bench --site "$SITE" run-tests --module "$module" >/tmp/tests.log 2>&1 || { cat /tmp/tests.log; exit 1; }
	# A module whose tests are all skipped, as those of Bankbote are without ERP-Germany, proves nothing.
	ran=$(grep -oE "Ran [0-9]+ tests?" /tmp/tests.log | tail -n 1)
	if [[ ! "$ran" =~ [1-9] ]] || grep -qE "skipped=[1-9]" /tmp/tests.log; then
		cat /tmp/tests.log
		echo "$module ran nothing or skipped tests: ${ran:-no count}"
		exit 1
	fi
	echo "$module: $ran, OK"
done
'
printf '\nIst-Versteuerung passed: %s\n' "$image"
