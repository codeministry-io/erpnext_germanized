#!/usr/bin/env bash
# Only in the fork codeministry-io/erpnext_germanized: prove the Ist-Versteuerung (section 20 UStG) in an image.
#
#   fork/site-test-ist.sh IMAGE
#
# Two sites, on the services of tests/site/compose.yaml. On the first, with every app of the image, fork/site_test_ist.py runs
# one company through Bankbote, ERP-Germany and Steuerbote together, which no test of a single app does. On the second the
# tests that Bankbote and Steuerbote bring for it run against the versions of the image; they use the same company and want
# it without the regime and the accounts the first one gives it. The second has every app but Automatisierungsbote: Bankbote
# asks it for a proposal per bank row, which costs two queries a row, and a test of Bankbote counts the queries of its list. The test packages Frappe wants for them go into
# the throwaway container alone. Every container and volume is removed at the end.
set -euo pipefail

readonly SITE=ist.localhost TESTS=ist-tests.localhost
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
timeout --kill-after=1m 45m "${compose[@]}" run --rm --no-deps --quiet-pull -T --env SITE="$SITE" --env TESTS="$TESTS" \
	--volume "$here:/opt/fork:ro" bench bash -c '
set -euo pipefail
bench set-config -g db_host db
for key in redis_cache redis_queue redis_socketio; do bench set-config -g "$key" redis://redis:6379; done
bench set-config -g chromium_path /usr/lib/chromium/chromium-headless-shell

mapfile -t all < <(jq -r "to_entries | sort_by(.value.idx) | .[1:] | .[].key" sites/apps.json)
for site in "$SITE" "$TESTS"; do
	apps=("${all[@]}")
	[[ "$site" = "$SITE" ]] || mapfile -t apps < <(printf "%s\n" "${all[@]}" | grep -vx automatisierungsbote)
	echo "==> $site with ${#apps[@]} of ${#all[@]} apps of the image"
	bench new-site "$site" --mariadb-user-host-login-scope=% --db-root-username root \
		--db-root-password "$DB_ROOT_PASSWORD" --admin-password "$ADMIN_PASSWORD" "${apps[@]/#/--install-app=}" \
		>/tmp/site.log 2>&1 || { cat /tmp/site.log; exit 1; }
	installed=$(bench --site "$site" list-apps --format json | sed -n "/^{/,\$p")
	for app in "${apps[@]}"; do
		jq -e --arg site "$site" --arg app "$app" ".[\$site] | index(\$app)" <<<"$installed" >/dev/null ||
			{ echo "$app is not installed on $site"; exit 1; }
	done
	echo "installed: ${apps[*]}"
	bench --site "$site" migrate >/tmp/migrate.log 2>&1 || { cat /tmp/migrate.log; exit 1; }
done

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
bench --site "$TESTS" set-config allow_tests true
failed=()
without="setUpClass \([a-z_.]+\.WithoutErpGermanyTest\)"
without+="|test_the_box_without_erp_germany_needs_no_pair_and_the_section_stays_hidden"
without+="|test_without_received_consideration_rows_that_break_a_rule_are_saved_and_stay"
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
	status=0
	bench --site "$TESTS" run-tests --module "$module" >/tmp/tests.log 2>&1 || status=$?
	# A module that runs nothing or skips proves nothing. Only what is for a site without ERP-Germany has to be skipped.
	ran=$(grep -oE "Ran [0-9]+ tests?" /tmp/tests.log | tail -n 1 || true)
	skipped=$(grep -oE "skipped=[0-9]+" /tmp/tests.log | tail -n 1 | cut -d = -f 2 || true)
	expected=$(grep -cE " = .*($without)" /tmp/tests.log || true)
	if [[ $status -ne 0 || ! "$ran" =~ [1-9] || "${skipped:-0}" -ne "$expected" ]]; then
		cat /tmp/tests.log
		echo "$module failed: exit $status, ${ran:-no count}, skipped ${skipped:-0}, expected $expected"
		failed+=("$module")
		continue
	fi
	echo "$module: $ran, OK, skipped $expected for a site without ERP-Germany"
done
if [[ ${#failed[@]} -gt 0 ]]; then
	echo "failed: ${failed[*]}"
	exit 1
fi
'
printf '\nIst-Versteuerung passed: %s\n' "$image"
