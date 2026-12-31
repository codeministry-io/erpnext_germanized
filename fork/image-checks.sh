#!/usr/bin/env bash
# Only in the fork codeministry-io/erpnext_germanized: the checks fork-image.yml runs for images that replace apps
# (cm-k8s-cluster spec 033, Automatisierungsbote since spec 037) or add apps (fork/extra-apps.json, cm-k8s-cluster spec 035). cm-k8s-cluster takes a new -ist image through Renovate like any patch under apps/, so
# nobody compares it by hand before it goes live; the run does, before the push (ISC-421).
#
#   bash fork/image-checks.sh compare <image> <reference> <name> <pins> <extras>   exit 1 with one ::error:: line per
#                                                          difference
#   bash fork/image-checks.sh compare-condition <workflow> the step Compare runs for replaced or added apps
#   bash fork/image-checks.sh extra-entries <extra-apps.json> <apps.json> <app-overrides.json>   the added apps before any
#                                                          fetch: "<app> <url> <tag>" per line, or ::error:: and exit 1
#   bash fork/image-checks.sh overrides <suffix> <file>    the file is a JSON array; suffix ist exactly when it replaces
#   bash fork/image-checks.sh pin-base <entry> <git ref>   the upstream release a replaced app builds on (v0.18.0), from
#                                                          its tag or, on any branch but fork, its commit
#   bash fork/image-checks.sh tag-free <image> <tag>       the planned tag is not on GHCR yet (no overwrite)
#   bash fork/image-checks.sh no-branch <url> <tag>        no branch named like the pinned tag (bench get-app --branch)
#   bash fork/image-checks.sh exit-status <release> <apps.json> <overrides>   per replaced app: does upstream's release
#                                                          carry its field (erfuellt) or not (offen); upstream-sync.yml
#   bash fork/image-checks.sh extra-status <release> <apps.json> <extra-apps.json>   per added app: does upstream list
#                                                          it (erfüllt) or not (offen); an empty file names none
#   bash fork/image-checks.sh selftest                     all of them against fixtures, no docker, no network
#
# <image> is the built image (local tag), <reference> the upstream image at the pin with digest, <name> the tag it is
# pushed as, <pins> the JSON of the label io.codeministry.erpnext.app-pins, <extras> that of the label
# io.codeministry.erpnext.extra-apps (each entry with app and version; either may be [], not both). Equal means: the
# upstream version (label org.opencontainers.image.version of the reference against that of the image without
# -ist<n> or -cm<n>), bench version and sites/apps.txt apart from the replaced and the added apps, pip freeze outside
# their entries, the field (FIELDS) of each replaced app present, and erp_germany.vat_share there when one of SHARE_APPS is
# replaced. Only the apps of ALLOWED may be replaced; any other app in <pins> is a difference too. Each added app stands once in sites/apps.txt, in bench
# version with exactly its version and with its editable line in pip freeze; it may be neither a replaced app nor one
# of the reference.
# Seams of the self-test: FACTS_DIR=<dir> reads the facts of an image from <dir>/<image with / : @ as _>.facts instead of
# docker; PUBLISHED=<file> lists published image refs instead of asking GHCR; INSPECT=<command> stands in for
# docker buildx imagetools inspect; HEADS=<file> lists "<url> <branch>" instead of git ls-remote; DOCTYPES=<dir> holds
# <app>@<tag>.json instead of the DocType files on GitHub.
set -uo pipefail

ALLOWED=(bankbote steuerbote automatisierungsbote versandbote)
# Per replaced app a field its contribution adds and upstream's release lacks: "<DocType file under apps/> <field>". The
# first part of the path is the app.
FIELDS=(
  "bankbote/bankbote/bankbote_reconciliation/doctype/reconciliation_settings/reconciliation_settings.json vat_transfer_accounts"
  "steuerbote/steuerbote/steuerbote/doctype/vat_return/vat_return.json receipts"
  "automatisierungsbote/automatisierungsbote/automatisierungsbote/doctype/automation_company_settings/automation_company_settings.json printed_names"
  "versandbote/versandbote/versandbote/doctype/dispatch_target/dispatch_target.json secret_address"
)
# Bankbote and Steuerbote take the tax a payment contains from erp_germany.vat_share, which this repository carries before
# upstream does; without it both refuse every payment of a company taxed on payments received.
SHARE_APPS=(bankbote steuerbote)
SHARE=erp_germany.vat_share

# facts <image>: sections separated by ---: the version label, bench version, sites/apps.txt, pip freeze, and one line
# "<field> <count>" per field of FIELDS and one for SHARE, 1 when Python finds both functions in the image.
facts() {
  if [[ -n ${FACTS_DIR:-} ]]; then
    cat "$FACTS_DIR/$(tr '/:@' '___' <<< "$1").facts"
    return
  fi
  docker image inspect --format '{{index .Config.Labels "org.opencontainers.image.version"}}' "$1"
  echo ---
  docker run --rm --platform linux/arm64 --entrypoint bash "$1" -c '
    cd /home/frappe/frappe-bench || exit 3
    bench version 2>/dev/null | sort
    echo ---
    sort sites/apps.txt
    echo ---
    { env/bin/python -m pip freeze 2>/dev/null || uv pip freeze --python env/bin/python 2>/dev/null; } | sort'
  echo ---
  local spec path field n
  for spec in "${FIELDS[@]}"; do
    read -r path field <<< "$spec"
    n=$(docker run --rm --platform linux/arm64 --entrypoint cat "$1" "/home/frappe/frappe-bench/apps/$path" 2> /dev/null \
      | jq --arg f "$field" '[.fields[]? | select(.fieldname == $f)] | length' 2> /dev/null)
    echo "$field ${n:-0}"
  done
  n=0
  docker run --rm --platform linux/arm64 --entrypoint env/bin/python "$1" \
    -c "from $SHARE import tax_of_payment, tax_share" > /dev/null 2>&1 && n=1
  echo "$SHARE $n"
}

part() { awk -v n="$2" 'BEGIN{p=0} /^---$/{p++; next} p==n' <<< "$1"; }
# ere <text>: the text as an extended regular expression that matches exactly it.
ere() { sed 's/[][\.^$*+?(){}|/]/\\&/g' <<< "$1"; }

compare() {
  local image="$1" reference="$2" name="$3" pins="$4" extras="$5" ist ref problems=() app apps=() extra_apps=()
  if ! jq -e 'type == "array"' <<< "$pins" > /dev/null 2>&1; then
    echo "::error::compare $name against $reference: the pins are no JSON array: $pins"
    return 1
  fi
  if ! jq -e 'type == "array" and all(.[]; (.app | type == "string") and (.app | test("^[a-z][a-z0-9_]*$")) and (.version | type == "string") and (.version | length > 0))' <<< "$extras" > /dev/null 2>&1; then
    echo "::error::compare $name against $reference: the extra apps are no JSON array of apps with a version: $extras"
    return 1
  fi
  if jq -e 'length == 0' <<< "$pins" > /dev/null && jq -e 'length == 0' <<< "$extras" > /dev/null; then
    echo "::error::compare $name against $reference: neither replaced nor extra apps; an image like upstream's needs no compare"
    return 1
  fi
  while IFS= read -r app; do
    if [[ " ${ALLOWED[*]} " == *" $app "* ]]; then
      apps+=("$app")
    else
      problems+=("pin names $app; only ${ALLOWED[*]} may be replaced")
    fi
  done < <(jq -r '.[].app' <<< "$pins")
  ist=$(facts "$image") || problems+=("facts of $image not readable")
  ref=$(facts "$reference") || problems+=("facts of $reference not readable")
  # The extra apps (fork/extra-apps.json, label io.codeministry.erpnext.extra-apps): each may stand in the image in
  # addition to upstream's apps, with exactly the version of its entry; none may be a replaced app or one of the
  # reference. One that is refused does not count as extra, so the comparison below still sees it as an app of its own.
  local -A want=()
  while IFS=$'\t' read -r app version; do
    [[ -z $app ]] && continue
    if [[ " ${ALLOWED[*]} " == *" $app "* || " ${apps[*]:-} " == *" $app "* ]]; then
      problems+=("extra app $app is a replaced app")
    elif [[ -n ${want[$app]:-} ]]; then
      problems+=("extra app $app is named twice")
    elif grep -qxF "$app" <<< "$(part "$ref" 2)" || grep -qE "^$app( |$)" <<< "$(part "$ref" 1)"; then
      problems+=("extra app $app is in the reference already")
    else
      want[$app]=$version
      extra_apps+=("$app")
    fi
  done < <(jq -r '.[] | [.app, .version] | @tsv' <<< "$extras")
  local replaced added
  replaced=$(IFS='|'; echo "${apps[*]:-none}")
  added=$(IFS='|'; echo "${extra_apps[*]:-none}")

  local v_ist v_ref
  v_ist=$(part "$ist" 0 | sed -E 's/-(ist|cm)[0-9]+$//')
  v_ref=$(part "$ref" 0 | sed -E 's/^v//')
  [[ -n $v_ref && $v_ist == "$v_ref" ]] || problems+=("upstream version ${v_ist:-none} of the image, ${v_ref:-none} of the reference (label org.opencontainers.image.version)")
  [[ $name == *":$v_ref-"* ]] || problems+=("the name $name does not carry the upstream version $v_ref")

  local bench_ist bench_ref d line have n
  bench_ist=$(part "$ist" 1); bench_ref=$(part "$ref" 1)
  [[ -n $bench_ist && -n $bench_ref ]] || problems+=("bench version gave nothing")
  d=$(diff <(grep -vE "^($replaced) " <<< "$bench_ref") <(grep -vE "^($replaced|$added) " <<< "$bench_ist") | grep '^[<>]' || true)
  [[ -z $d ]] || problems+=("bench version differs: $(paste -sd ';' - <<< "$d")")

  d=$(diff <(part "$ref" 2) <(part "$ist" 2 | grep -vxE "$added") | grep '^[<>]' || true)
  [[ -z $d ]] || problems+=("sites/apps.txt differs: $(paste -sd ';' - <<< "$d")")

  for app in "${extra_apps[@]}"; do
    [[ $(grep -cxF "$app" <<< "$(part "$ist" 2)") -eq 1 ]] || problems+=("extra app $app is not once in sites/apps.txt")
    # bench version prints "<app> <version> <branch or commit>", for an app without .git "<app> <version>  ()";
    # the second field is the version.
    line=$(grep -E "^$app( |$)" <<< "$bench_ist" || true)
    n=$(grep -c . <<< "$line")
    have=$(awk '{print $2}' <<< "$line")
    if [[ -z $line ]]; then
      problems+=("extra app $app is missing in bench version")
    elif [[ $n -ne 1 ]]; then
      problems+=("bench version names $app $n times")
    elif [[ $have != "${want[$app]}" ]]; then
      problems+=("bench version names $app $have, the extra apps want $app ${want[$app]}")
    fi
    grep -qE "/apps/$app$" <<< "$(part "$ist" 3)" || problems+=("extra app $app has no editable line in pip freeze")
  done

  # pip freeze without the entries of the replaced apps: the editable line names their path, the comment pip writes
  # above it their version. Of the extra apps only the editable line and a comment with exactly their version.
  local skip pip_ist pip_ref extra_skip=""
  skip="(/apps/($replaced)$)|(^($replaced)( @|==))|(\\(($replaced)==[^)]*\\)$)"
  for app in "${extra_apps[@]}"; do
    extra_skip+="|(/apps/$app$)|(\\(${app//_/[-_]}==$(ere "${want[$app]}")\\)$)"
  done
  pip_ist=$(part "$ist" 3 | grep -vE "$skip$extra_skip" || true)
  pip_ref=$(part "$ref" 3 | grep -vE "$skip" || true)
  [[ -n $pip_ist && -n $pip_ref ]] || problems+=("pip freeze gave nothing")
  d=$(diff <(echo "$pip_ref") <(echo "$pip_ist") | grep '^[<>]' || true)
  [[ -z $d ]] || problems+=("pip freeze differs: $(paste -sd ';' - <<< "$d")")

  # The field of each replaced app (FIELDS) carries its contribution; the field of an app that is not replaced is not
  # demanded, and an image with extra apps only has none to carry.
  local fields=0 wanted=0 field n result spec
  if ((${#apps[@]} > 0)) || jq -e 'length > 0' <<< "$pins" > /dev/null; then
    for spec in "${FIELDS[@]}"; do
      [[ " ${apps[*]:-} " == *" ${spec%%/*} "* ]] || continue
      read -r _ field <<< "$spec"
      wanted=$((wanted + 1))
      n=$(part "$ist" 4 | awk -v f="$field" '$1 == f {print $2; exit}')
      if [[ ${n:-0} -ge 1 ]]; then fields=$((fields + 1)); else problems+=("field $field missing"); fi
    done
    for app in "${SHARE_APPS[@]}"; do
      [[ " ${apps[*]:-} " == *" $app "* ]] || continue
      n=$(part "$ist" 4 | awk -v f="$SHARE" '$1 == f {print $2; exit}')
      [[ ${n:-0} -ge 1 ]] || problems+=("$SHARE missing, which ${SHARE_APPS[*]} need")
      break
    done
    result="equal outside ${replaced//|/ and }"
  else
    result="equal outside no replaced app"
  fi
  if ((${#extra_apps[@]} > 0)); then
    result+=", extra $(for app in "${extra_apps[@]}"; do printf '%s %s\n' "$app" "${want[$app]}"; done | paste -sd ',' - | sed 's/,/, /g')"
  fi
  if ((${#apps[@]} > 0)) || jq -e 'length > 0' <<< "$pins" > /dev/null; then
    result+=", fields $fields of $wanted"
  fi

  if ((${#problems[@]} > 0)); then
    local p
    for p in "${problems[@]}"; do echo "::error::compare $name against $reference: $p"; done
    return 1
  fi
  echo "compare $name against $reference: $result"
}

# overrides <suffix> <file>: the file of replaced apps is a JSON array (an empty or missing file is []), and the
# suffix is ist exactly when it replaces apps, so the compare runs for every -ist image and only for those.
overrides() {
  local suffix="$1" file="$2" json='[]'
  if [[ -s $file ]]; then
    if ! json=$(jq -c . "$file" 2> /dev/null) || ! jq -e 'type == "array"' <<< "$json" > /dev/null; then
      echo "::error::$file is no JSON array."
      return 1
    fi
  fi
  if [[ $suffix == ist && $json == '[]' ]]; then
    echo "::error::fork/image-suffix says ist, but $file replaces no app."
    return 1
  fi
  if [[ $suffix != ist && $json != '[]' ]]; then
    echo "::error::$file replaces apps, but fork/image-suffix says $suffix, not ist."
    return 1
  fi
  echo "overrides: suffix $suffix, $(jq length <<< "$json") replaced apps"
}

# pin-base <entry of fork/app-overrides.json> <git ref of the run>: the upstream release the replaced app builds on, such
# as v0.18.0. A tag v0.18.0-ist.1 names it. A commit does not, so there the version of the entry does, which the run compares
# with __version__ at that commit. Only a run off the branch fork may take a commit: an image that can be published is
# built from tags, so a branch with commits that reaches fork by mistake builds and publishes nothing.
pin-base() {
  local entry="$1" ref="$2" app tag commit version
  app=$(jq -r '.replaces // "" | split("/") | last // "?"' <<< "$entry")
  tag=$(jq -r '.branch // empty' <<< "$entry")
  commit=$(jq -r '.commit // empty' <<< "$entry")
  version=$(jq -r '.version // empty' <<< "$entry")
  if [[ -n $tag && -n $commit ]]; then
    echo "::error::pin $app names a tag and a commit; one of them is the pin."
  elif [[ -n $commit && ! $commit =~ ^[0-9a-f]{40}$ ]]; then
    echo "::error::pin $app $commit is no full commit of 40 characters."
  elif [[ -n $commit && $ref == refs/heads/fork ]]; then
    echo "::error::pin $app $commit is a commit; an image of the branch fork is built from tags like v0.18.0-ist.1."
  elif [[ -n $commit && ! $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    echo "::error::pin $app $commit has the version ${version:-none}, not one of a release like 0.18.0."
  elif [[ -n $commit ]]; then
    echo "v$version"
    return 0
  elif [[ $tag =~ ^(v[0-9]+\.[0-9]+\.[0-9]+)-ist\.[1-9][0-9]*$ ]]; then
    echo "${BASH_REMATCH[1]}"
    return 0
  else
    echo "::error::pin $app ${tag:-(none)} is no tag like v0.14.0-ist.1; a branch is no pin."
  fi
  return 1
}

# tag-free <image> <tag>: the number of the tag comes from the git tags cm/*; a push whose git tag failed would let the
# next run overwrite a published image under the same tag (review of cm-k8s-cluster PR #491, P1).
# Fail closed: only an answer "not found" from the registry means free; any other failure (network, auth, rate limit)
# stops the run, so an outage can never let a run overwrite a published tag.
tag-free() {
  local ref="$1:$2" found=1 out
  if [[ -n ${PUBLISHED:-} ]]; then
    grep -qxF "$ref" "$PUBLISHED" || found=0
  elif ! out=$(${INSPECT:-docker buildx imagetools inspect} "$ref" 2>&1); then
    if grep -qiE "(^|[: ])not found$|MANIFEST_UNKNOWN|manifest unknown" <<< "$out"; then
      found=0
    else
      echo "::error::GHCR did not answer whether $ref exists: $(tail -n 1 <<< "$out")"
      return 1
    fi
  fi
  if ((found)); then
    echo "::error::$ref is already published, but git tag cm/$2 is missing; tag the commit of that image first (FORK.md)."
    return 1
  fi
  echo "tag-free: $ref is not published yet"
}

# no-branch <url> <tag>: bench get-app clones with --branch, which takes a branch of the same name before the tag.
no-branch() {
  local heads
  if [[ -n ${HEADS:-} ]]; then
    heads=$(awk -v u="$1" -v t="$2" '$1 == u && $2 == t' "$HEADS")
  elif ! heads=$(git ls-remote --heads -- "$1" "refs/heads/$2" 2>&1); then
    # Fail closed: a repository that does not answer is no proof that no such branch exists.
    echo "::error::$1 did not answer whether it has a branch $2: $(tail -n 1 <<< "$heads")"
    return 1
  fi
  if [[ -n $heads ]]; then
    echo "::error::$1 has a branch $2 next to the tag $2; bench get-app --branch would take the branch."
    return 1
  fi
  echo "no-branch: $1 has no branch $2"
}

# extra-status <release> <apps.json of that release> <fork/extra-apps.json>: for each app the fork adds, whether upstream's
# release lists its url. An empty or missing list names no app and reports nothing open (it ran once with an empty url
# and reported "offen", review of cm-k8s-cluster PR #502, m3).
extra-status() {
  local release="$1" apps_json="$2" extra="$3" all=erfuellt url state urls n=0
  urls=$(jq -r '.[]?.url // empty' "$extra" 2> /dev/null | grep -v '^$' || true)
  if [[ -z $urls ]]; then
    echo "Ausstieg: keine zusaetzliche App in $extra (upstream $release)"
    return 0
  fi
  while IFS= read -r url; do
    n=$((n + 1))
    if jq -e --arg u "$url" 'any(.[]; .url == $u)' "$apps_json" > /dev/null; then state=erfuellt; else state=offen; all=offen; fi
    echo "Ausstieg: $url in apps.json von upstream $release: $state"
  done <<< "$urls"
  echo "Ausstieg: $all (upstream $release, $n zusaetzliche Apps)"
}

# exit-status <release> <apps.json of that release> <fork/app-overrides.json>: for each replaced app, the tag upstream's
# release pins and whether the DocType file of the app at that tag carries the field of its contribution (FIELDS):
# "erfuellt" or "offen", one line each and a last line for all (cm-k8s-cluster spec 033, ISC-415). An unreadable file
# stops with an error. The probe upstream of cm-k8s-cluster reads the same and must agree.
exit-status() {
  local release="$1" apps_json="$2" overrides="$3" all=erfuellt entry replaces app pin spec path field json state
  if [[ ! -s $overrides ]] || ! jq -e 'type == "array" and length > 0' "$overrides" > /dev/null 2>&1; then
    echo "Ausstieg Ist: keine ersetzte App in $overrides"
    return 0
  fi
  while IFS= read -r entry; do
    replaces=$(jq -r .replaces <<< "$entry"); app=${replaces##*/}
    pin=$(jq -r --arg u "$replaces" '[.[] | select(.url == $u) | .branch][0] // empty' "$apps_json")
    spec=""
    for s2 in "${FIELDS[@]}"; do [[ $s2 == "$app/"* ]] && spec=$s2; done
    path="" field=""
    read -r path field <<< "$spec"
    state=offen
    if [[ -n $pin && -n $spec ]]; then
      if [[ -n ${DOCTYPES:-} ]]; then
        json=$(cat "$DOCTYPES/$app@$pin.json" 2> /dev/null)
      else
        json=$(curl -fsSL -m 60 "https://raw.githubusercontent.com/encircle360-oss/$app/$pin/${path#*/}" 2> /dev/null)
      fi
      if [[ -z $json ]]; then
        echo "::error::the DocType file of $app at $pin is not readable"
        return 1
      fi
      if [[ $(jq --arg f "$field" '[.fields[]? | select(.fieldname == $f)] | length' <<< "$json") -ge 1 ]]; then
        state=erfuellt
      fi
    fi
    [[ $state == offen ]] && all=offen
    echo "Ausstieg Ist: $app ${pin:-(nicht in apps.json)} in upstream $release: ${field:-?} $state"
  done < <(jq -c '.[]' "$overrides")
  echo "Ausstieg Ist: $all (upstream $release)"
}

# compare-condition <workflow>: the step Compare with the reference image runs when the image replaces apps or adds
# extra apps (cm-k8s-cluster spec 035, ISC-428); an image with extra apps only is compared as well.
compare-condition() {
  local cond
  cond=$(awk '/- name: Compare with the reference image/ {found = 1; next} found && /^ *- name:/ {exit} found && /^ *if:/ {print; exit}' "$1")
  local expr
  expr=$(sed -E "s/^ *if: *//; s/^\\\$\\{\\{ *//; s/ *\\}\\}$//; s/ +/ /g; s/ +$//" <<< "$cond")
  # Exactly one of the two orders of the one condition; anything added to it (&& false, a third term) is refused.
  if [[ $expr == "steps.plan.outputs.pins != '[]' || steps.plan.outputs.extras != '[]'" \
     || $expr == "steps.plan.outputs.extras != '[]' || steps.plan.outputs.pins != '[]'" ]]; then
    echo "compare-condition: the step Compare runs for replaced or extra apps: ${cond#*if: }"
    return 0
  fi
  echo "::error::the step Compare of $1 runs on '${cond#*if: }', not for replaced or extra apps"
  return 1
}

# extra-entries <fork/extra-apps.json> <apps.json of upstream> <fork/app-overrides.json>: the added apps, checked before
# anything is fetched or built (review of PR #36): a JSON array of {url, branch}; the app name (last part of the url) a
# module name; neither a url nor an app name of upstream's apps.json (frappe included), nor a replaced app (ALLOWED and
# the overrides); no app twice; the tag a release tag vX.Y.Z. Prints "<app> <url> <tag>" per app, nothing for an
# empty or missing list; a refused list prints one ::error:: line per problem and exits 1.
extra-entries() {
  local file="$1" apps_json="$2" overrides="$3" json='[]' entry url tag app problems=() lines=()
  local -A seen=()
  if [[ -s $file ]]; then
    if ! json=$(jq -c . "$file" 2> /dev/null) || ! jq -e 'type == "array"' <<< "$json" > /dev/null; then
      echo "::error::$file is no JSON array."
      return 1
    fi
  fi
  local upstream_names replaced_names
  upstream_names=$( { echo frappe; jq -r '.[]?.url // empty' "$apps_json" 2> /dev/null; } | sed -E 's#/+$##; s#\.git$##; s#.*/##' | tr '[:upper:]' '[:lower:]')
  replaced_names=$( { printf '%s\n' "${ALLOWED[@]}"; [[ -s $overrides ]] && jq -r '.[]?.replaces // empty' "$overrides" 2> /dev/null; } | sed -E 's#.*/##')
  while IFS= read -r entry; do
    [[ -z $entry ]] && continue
    url=$(jq -r '.url // empty' <<< "$entry")
    tag=$(jq -r '.branch // empty' <<< "$entry")
    app=${url##*/}
    if [[ ! $app =~ ^[a-z][a-z0-9_]*$ ]]; then
      problems+=("extra $url: the app name '$app' is no module name; fork-image.yml reads its version from <app>/__init__.py.")
      continue
    fi
    if jq -e --arg url "$url" 'any(.[]?; (.url | ascii_downcase) == ($url | ascii_downcase))' "$apps_json" > /dev/null 2>&1; then
      problems+=("extra $app: upstream's apps.json lists $url already; take it out of $file (FORK.md).")
    elif grep -qxF "$app" <<< "$replaced_names"; then
      problems+=("extra $app: $app is a replaced app (fork/app-overrides.json); an app is either replaced or added.")
    elif grep -qxF "$app" <<< "$upstream_names"; then
      problems+=("extra $app: upstream's apps.json has an app named $app already; two apps of one name cannot share apps/$app.")
    fi
    if [[ -n ${seen[$app]:-} ]]; then
      problems+=("extra $app: $file names $app twice.")
    fi
    seen[$app]=1
    if [[ ! $tag =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
      problems+=("extra $app ${tag:-(no branch)} is no release tag like v0.2.1; a branch or a commit is no pin.")
    fi
    lines+=("$app $url $tag")
  done < <(jq -c '.[]' <<< "$json")
  if ((${#problems[@]} > 0)); then
    local p
    for p in "${problems[@]}"; do echo "::error::$p"; done
    return 1
  fi
  ((${#lines[@]} > 0)) && printf '%s\n' "${lines[@]}"
  return 0
}

# Self-test: a good pair of facts, then one difference per case; each case names the difference it expects. Then the
# plan checks, each once green and once red.
selftest() {
  local dir rc=0
  dir=$(mktemp -d)
  local img=local/ist:ci ref=ghcr.io/up/erp:16.61.0-28@sha256:0 name=ghcr.io/x/erp:16.61.0-28-ist9
  local pins='[{"app":"bankbote"},{"app":"steuerbote"}]'
  good_ref() {
    printf '%s\n' v16.61.0-28 --- 'bankbote 0.14.0' 'erpnext 16.61.0' 'frappe 16.61.0' 'steuerbote 0.16.0' --- \
      bankbote erpnext frappe steuerbote --- '# Editable install with no version control (bankbote==0.14.0)' \
      '-e /home/frappe/frappe-bench/apps/bankbote' 'holidays==0.109' 'six==1.17.0' --- 'vat_transfer_accounts 0' 'receipts 0' 'erp_germany.vat_share 0'
  }
  good_ist() {
    printf '%s\n' 16.61.0-28-ist9 --- 'bankbote 0.14.1.dev0' 'erpnext 16.61.0' 'frappe 16.61.0' 'steuerbote 0.16.0' --- \
      bankbote erpnext frappe steuerbote --- '# Editable install with no version control (bankbote==0.14.1.dev0)' \
      '-e /home/frappe/frappe-bench/apps/bankbote' 'holidays==0.109' 'six==1.17.0' --- 'vat_transfer_accounts 1' 'receipts 1' 'erp_germany.vat_share 1'
  }
  # The image with the extra app stempelwerk 0.2.1 (fork/extra-apps.json) besides the replaced apps. bench version
  # prints an app without .git as "<app> <version>  ()" (run 49127601348 of fork-image.yml), so the fixture does too.
  good_extra() {
    printf '%s\n' 16.61.0-28-ist9 --- 'bankbote 0.14.1.dev0' 'erpnext 16.61.0' 'frappe 16.61.0' 'stempelwerk 0.2.1  ()' 'steuerbote 0.16.0' --- \
      bankbote erpnext frappe stempelwerk steuerbote --- '# Editable install with no version control (bankbote==0.14.1.dev0)' \
      '-e /home/frappe/frappe-bench/apps/bankbote' '# Editable install with no version control (stempelwerk==0.2.1)' \
      '-e /home/frappe/frappe-bench/apps/stempelwerk' 'holidays==0.109' 'six==1.17.0' --- 'vat_transfer_accounts 1' 'receipts 1' 'erp_germany.vat_share 1'
  }
  # The image with the extra app only, no app replaced: upstream's apps as upstream builds them, suffix cm.
  good_cm() {
    printf '%s\n' 16.61.0-28-cm9 --- 'bankbote 0.14.0' 'erpnext 16.61.0' 'frappe 16.61.0' 'stempelwerk 0.2.1  ()' 'steuerbote 0.16.0' --- \
      bankbote erpnext frappe stempelwerk steuerbote --- '# Editable install with no version control (bankbote==0.14.0)' \
      '-e /home/frappe/frappe-bench/apps/bankbote' '# Editable install with no version control (stempelwerk==0.2.1)' \
      '-e /home/frappe/frappe-bench/apps/stempelwerk' 'holidays==0.109' 'six==1.17.0' --- 'vat_transfer_accounts 0' 'receipts 0' 'erp_germany.vat_share 0'
  }
  # Upstream's image and the image with Automatisierungsbote replaced as well (cm-k8s-cluster spec 037): the facts of a
  # real image carry one line per field of FIELDS, so these do too.
  good_ref_bot() {
    printf '%s\n' v16.61.0-28 --- 'automatisierungsbote 0.11.3' 'bankbote 0.14.0' 'erpnext 16.61.0' 'frappe 16.61.0' 'steuerbote 0.16.0' --- \
      automatisierungsbote bankbote erpnext frappe steuerbote --- '# Editable install with no version control (automatisierungsbote==0.11.3)' \
      '-e /home/frappe/frappe-bench/apps/automatisierungsbote' '# Editable install with no version control (bankbote==0.14.0)' \
      '-e /home/frappe/frappe-bench/apps/bankbote' 'holidays==0.109' 'six==1.17.0' --- 'vat_transfer_accounts 0' 'receipts 0' 'printed_names 0' 'erp_germany.vat_share 0'
  }
  good_bot() {
    printf '%s\n' 16.61.0-28-ist9 --- 'automatisierungsbote 0.11.4.dev0' 'bankbote 0.14.1.dev0' 'erpnext 16.61.0' 'frappe 16.61.0' 'steuerbote 0.16.0' --- \
      automatisierungsbote bankbote erpnext frappe steuerbote --- '# Editable install with no version control (automatisierungsbote==0.11.4.dev0)' \
      '-e /home/frappe/frappe-bench/apps/automatisierungsbote' '# Editable install with no version control (bankbote==0.14.1.dev0)' \
      '-e /home/frappe/frappe-bench/apps/bankbote' 'holidays==0.109' 'six==1.17.0' --- 'vat_transfer_accounts 1' 'receipts 1' 'printed_names 1' 'erp_germany.vat_share 1'
  }
  local pins_bot='[{"app":"bankbote"},{"app":"steuerbote"},{"app":"automatisierungsbote"}]'
  local extra='[{"app":"stempelwerk","version":"0.2.1"}]'
  local want expect label old new out got gen
  # Each case replaces the line <old> of the good facts of the image by <new> (awk turns \n into a line break; an empty
  # <new> drops the line). A label with [extra] starts from the image with the extra app, one with [cm] from the image
  # with the extra app only, one with [bot] from upstream's image and the image with Automatisierungsbote replaced too.
  while IFS='|' read -r want expect label old new; do
    if [[ $label == *"[bot]"* ]]; then good_ref_bot; else good_ref; fi > "$dir/$(tr '/:@' '___' <<< "$ref").facts"
    gen=good_ist
    local p="$pins" e='[]' n="$name"
    [[ $label == *"[bot]"* ]] && gen=good_bot && p=$pins_bot
    [[ $label == *"not pinned"* ]] && p=$pins
    [[ $label == *"[extra]"* ]] && gen=good_extra && e=$extra
    [[ $label == *"[cm]"* ]] && gen=good_cm && e=$extra && p='[]' && n=ghcr.io/x/erp:16.61.0-28-cm9
    "$gen" | awk -v o="$old" -v n="$new" 'o != "" && $0 == o {if (n != "") print n; next} {print}' \
      > "$dir/$(tr '/:@' '___' <<< "$img").facts"
    [[ $label == *"other app"* ]] && p='[{"app":"bankbote"},{"app":"hrms"}]'
    [[ $label == *"empty pins"* ]] && p='[]'
    [[ $label == *"extra app of upstream"* ]] && e='[{"app":"erpnext","version":"16.61.0"}]'
    [[ $label == *"extra app replaced"* ]] && e='[{"app":"bankbote","version":"0.14.1.dev0"}]'
    [[ $label == *"extra app twice"* ]] && e='[{"app":"stempelwerk","version":"0.2.1"},{"app":"stempelwerk","version":"0.2.1"}]'
    [[ $label == *"extra app without version"* ]] && e='[{"app":"stempelwerk"}]'
    [[ $label == *"extras no array"* ]] && e='{"app":"stempelwerk","version":"0.2.1"}'
    if [[ $label == *"both pip freezes empty"* ]]; then
      local fx
      for fx in "$ref" "$img"; do
        grep -vE '==|^-e|^#' "$dir/$(tr '/:@' '___' <<< "$fx").facts" > "$dir/tmp" || true
        mv "$dir/tmp" "$dir/$(tr '/:@' '___' <<< "$fx").facts"
      done
    fi
    out=$(FACTS_DIR="$dir" compare "$img" "$ref" "$n" "$p" "$e" 2>&1)
    got=$?
    # A label with (alone) must fail with exactly its one error, so the case cannot pass on another difference.
    if [[ $label == *"(alone)"* && $(grep -c '^::error::' <<< "$out") -ne 1 ]]; then
      echo "FAIL image-checks selftest: $label: want exactly one error: $out"
      rc=1
    elif [[ $got -ne $want ]] || ! grep -qF -- "$expect" <<< "$out"; then
      echo "FAIL image-checks selftest: $label: exit $got, want $want with '$expect': $out"
      rc=1
    else
      echo "OK   image-checks selftest: $label: exit $got, $(grep -F -- "$expect" <<< "$out" | head -n 1 | sed 's/.*: //')"
    fi
  done << 'EOT'
0|equal outside bankbote and steuerbote, fields 2 of 2|equal apart from the replaced apps||
1|upstream version 16.61.0-29 of the image|another upstream version|16.61.0-28-ist9|16.61.0-29-ist9
1|bench version differs|another version of an app that is not replaced|erpnext 16.61.0|erpnext 16.61.1
1|sites/apps.txt differs|an app more in sites/apps.txt|frappe|frappe\nhrms
1|pip freeze differs: < six==1.17.0;> six==1.16.0|another version of a package|six==1.17.0|six==1.16.0
1|pip freeze differs: > tomli-w==1.2.0|a package more|six==1.17.0|six==1.17.0\ntomli-w==1.2.0
1|field receipts missing|a field missing|receipts 1|receipts 0
1|erp_germany.vat_share missing|the share of tax missing (alone)|erp_germany.vat_share 1|erp_germany.vat_share 0
1|pin names hrms|other app in the pins||
1|neither replaced nor extra apps|empty pins and no extra apps||
1|pip freeze gave nothing|both pip freezes empty||
0|equal outside bankbote and steuerbote, extra stempelwerk 0.2.1, fields 2 of 2|[extra] equal apart from the replaced and the extra apps||
0|equal outside no replaced app, extra stempelwerk 0.2.1|[cm] equal apart from the extra app, no app replaced||
1|bench version differs: < bankbote 0.14.0;> bankbote 0.14.1.dev0|[cm] another version of an app that is not replaced|bankbote 0.14.0|bankbote 0.14.1.dev0
1|extra app stempelwerk is missing in bench version|[extra] the extra app missing in bench version|stempelwerk 0.2.1  ()|
1|extra app stempelwerk is not once in sites/apps.txt|[extra] the extra app missing in sites/apps.txt|stempelwerk|
1|bench version names stempelwerk 0.2.0, the extra apps want stempelwerk 0.2.1|[extra] another version of the extra app|stempelwerk 0.2.1  ()|stempelwerk 0.2.0  ()
1|bench version names stempelwerk 2 times|[extra] bench version names the extra app two times|stempelwerk 0.2.1  ()|stempelwerk 0.2.1  ()\nstempelwerk 0.2.1  ()
1|pip freeze differs: > # Editable install with no version control (stempelwerk==0.2.0)|[extra] another version of the extra app in pip freeze|# Editable install with no version control (stempelwerk==0.2.1)|# Editable install with no version control (stempelwerk==0.2.0)
1|extra app stempelwerk has no editable line in pip freeze|[extra] no editable line of the extra app|-e /home/frappe/frappe-bench/apps/stempelwerk|
1|sites/apps.txt differs: > hrms|[extra] an app more beside the extra app|stempelwerk|stempelwerk\nhrms
1|bench version differs: > hrms 16.0.0|[extra] an app more in bench version beside the extra app|stempelwerk 0.2.1  ()|stempelwerk 0.2.1  ()\nhrms 16.0.0
1|pip freeze differs: > tomli-w==1.2.0|[extra] a package more beside the extra app|six==1.17.0|six==1.17.0\ntomli-w==1.2.0
1|extra app erpnext is in the reference already|extra app of upstream (alone)||
1|extra app bankbote is a replaced app|extra app replaced (alone)||
1|extra app stempelwerk is named twice|[extra] extra app twice||
1|no JSON array of apps with a version|[extra] extra app without version||
1|no JSON array of apps with a version|[extra] extras no array||
0|equal outside bankbote and steuerbote and automatisierungsbote, fields 3 of 3|[bot] equal apart from the three replaced apps||
1|field printed_names missing|[bot] the field of the replaced Automatisierungsbote missing (alone)|printed_names 1|printed_names 0
1|field printed_names missing|[bot] no line for the field of the replaced Automatisierungsbote (alone)|printed_names 1|
1|field vat_transfer_accounts missing|[bot] the field of Bankbote missing beside Automatisierungsbote (alone)|vat_transfer_accounts 1|vat_transfer_accounts 0
1|bench version differs: < automatisierungsbote 0.11.3;> automatisierungsbote 0.11.4.dev0|[bot] Automatisierungsbote changed, but not pinned||
0|equal outside bankbote and steuerbote, fields 2 of 2|the field of an app that is not replaced is not demanded|receipts 1|receipts 1\nprinted_names 0
EOT
  # The step Compare of fork-image.yml runs for replaced or extra apps, not only for replaced ones.
  local workflow
  workflow="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/.github/workflows/fork-image.yml"
  printf '      - name: Compare with the reference image\n        if: steps.plan.outputs.pins != %s\n' "'[]'" > "$dir/pins-only.yml"
  # The plan checks.
  printf '[{"app":"x"}]\n' > "$dir/pins.json"; printf '{"app":"x"}\n' > "$dir/object.json"; : > "$dir/empty.json"
  printf 'ghcr.io/x/erp:16.61.0-28-ist1\n' > "$dir/published"; printf 'https://github.com/x/app v0.1.0-ist.2\n' > "$dir/heads"
  mkdir -p "$dir/dt" "$dir/dt2" "$dir/none"
  printf '[{"url":"https://github.com/encircle360-oss/bankbote","branch":"v0.15.0"},{"url":"https://github.com/encircle360-oss/steuerbote","branch":"v0.16.0"}]\n' > "$dir/apps.json"
  printf '[]\n' > "$dir/empty-extra.json"
  printf '[{"url":"https://github.com/encircle360-oss/bankbote","branch":"x"},{"url":"https://github.com/frappe/insights","branch":"y"}]\n' > "$dir/extra.json"
  printf '[{"replaces":"https://github.com/encircle360-oss/bankbote"},{"replaces":"https://github.com/encircle360-oss/steuerbote"}]\n' > "$dir/over.json"
  printf '[{"url":"https://github.com/encircle360-oss/bankbote","branch":"v0.15.0"},{"url":"https://github.com/encircle360-oss/steuerbote","branch":"v0.16.0"},{"url":"https://github.com/encircle360-oss/automatisierungsbote","branch":"v0.11.3"}]\n' > "$dir/apps3.json"
  printf '[{"replaces":"https://github.com/encircle360-oss/bankbote"},{"replaces":"https://github.com/encircle360-oss/steuerbote"},{"replaces":"https://github.com/encircle360-oss/automatisierungsbote"}]\n' > "$dir/over3.json"
  printf '[{"url":"https://github.com/frappe/erpnext","branch":"v16.61.0"},{"url":"https://github.com/encircle360-oss/bankbote","branch":"v0.15.0"}]\n' > "$dir/up-apps.json"
  printf '[{"url":"https://github.com/codeministry-io/stempelwerk","branch":"v0.2.1"}]\n' > "$dir/x-good.json"
  printf '[{"url":"https://github.com/codeministry-io/erpnext","branch":"v0.1.0"}]\n' > "$dir/x-upname.json"
  printf '[{"url":"https://github.com/codeministry-io/steuerbote","branch":"v0.1.0"}]\n' > "$dir/x-replaced.json"
  printf '[{"url":"https://github.com/codeministry-io/stempelwerk","branch":"v0.2.1"},{"url":"https://github.com/other/stempelwerk","branch":"v0.2.1"}]\n' > "$dir/x-twice.json"
  printf '[{"url":"https://github.com/frappe/erpnext","branch":"v16.61.0"}]\n' > "$dir/x-upurl.json"
  printf '[{"url":"https://github.com/codeministry-io/stempelwerk","branch":"main"}]\n' > "$dir/x-branch.json"
  printf '[{"url":"https://github.com/codeministry-io/frappe","branch":"v1.0.0"}]\n' > "$dir/x-frappe.json"
  printf '      - name: Compare with the reference image\n        if: steps.plan.outputs.pins != %s || steps.plan.outputs.extras != %s && false\n' "'[]'" "'[]'" > "$dir/and-false.yml"
  # shellcheck disable=SC2016 # ${{ }} is GitHub expression syntax written into the fixture, not a shell expansion
  printf '      - name: Compare with the reference image\n        if: ${{ steps.plan.outputs.extras != %s || steps.plan.outputs.pins != %s }}\n' "'[]'" "'[]'" > "$dir/reversed.yml"
  printf '{"fields":[{"fieldname":"vat_transfer_accounts"}]}\n' > "$dir/dt/bankbote@v0.15.0.json"
  printf '{"fields":[{"fieldname":"taxation_type"}]}\n' > "$dir/dt/steuerbote@v0.16.0.json"
  cp "$dir/dt/bankbote@v0.15.0.json" "$dir/dt2/"; printf '{"fields":[{"fieldname":"receipts"}]}\n' > "$dir/dt2/steuerbote@v0.16.0.json"
  printf '{"fields":[{"fieldname":"title"}]}\n' > "$dir/dt/automatisierungsbote@v0.11.3.json"
  printf '{"fields":[{"fieldname":"title"},{"fieldname":"printed_names"}]}\n' > "$dir/dt2/automatisierungsbote@v0.11.3.json"
  local sha=0123456789abcdef0123456789abcdef01234567 replaces='"replaces":"https://github.com/encircle360-oss/x"'
  printf '{%s,"branch":"v0.18.0-ist.1","version":"0.18.0"}\n' "$replaces" > "$dir/p-tag"
  printf '{%s,"commit":"%s","version":"0.18.0"}\n' "$replaces" "$sha" > "$dir/p-commit"
  printf '{%s,"commit":"%s","version":"0.18.0"}\n' "$replaces" "${sha:0:7}" > "$dir/p-short"
  printf '{%s,"commit":"%s","version":"0.18.1.dev0"}\n' "$replaces" "$sha" > "$dir/p-dev"
  printf '{%s,"branch":"v0.18.0-ist.1","commit":"%s","version":"0.18.0"}\n' "$replaces" "$sha" > "$dir/p-both"
  printf '{%s,"branch":"feat/ist","version":"0.18.0"}\n' "$replaces" > "$dir/p-branch"
  # shellcheck disable=SC2016 # the fake commands expand $1 when they run, not here
  printf '#!/usr/bin/env bash\necho "ERROR: $1: not found"; exit 1\n' > "$dir/inspect-missing"
  printf '#!/usr/bin/env bash\necho "ERROR: failed to do request: Head \\"https://ghcr.io/v2/x/manifests/1\\": dial tcp: lookup ghcr.io: no such host"; exit 1\n' > "$dir/inspect-down"
  chmod +x "$dir/inspect-missing" "$dir/inspect-down"
  local cmd
  while IFS='|' read -r want expect label cmd; do
    out=$(PUBLISHED="$dir/published" HEADS="$dir/heads" eval "$cmd" 2>&1)
    got=$?
    if [[ $got -ne $want ]] || ! grep -qF -- "$expect" <<< "$out"; then
      echo "FAIL image-checks selftest: $label: exit $got, want $want with '$expect': $out"
      rc=1
    else
      echo "OK   image-checks selftest: $label: exit $got"
    fi
  done << EOT
0|suffix ist, 1 replaced apps|overrides: ist with replaced apps|overrides ist $dir/pins.json
0|suffix cm, 0 replaced apps|overrides: cm without replaced apps|overrides cm $dir/empty.json
1|replaces no app|overrides: ist without replaced apps|overrides ist $dir/empty.json
1|not ist|overrides: replaced apps under cm|overrides cm $dir/pins.json
1|no JSON array|overrides: an object instead of an array|overrides ist $dir/object.json
0|not published yet|tag-free: a new tag|tag-free ghcr.io/x/erp 16.61.0-28-ist2
1|already published|tag-free: a tag that is on GHCR|tag-free ghcr.io/x/erp 16.61.0-28-ist1
0|has no branch|no-branch: only the tag|no-branch https://github.com/x/app v0.1.0-ist.1
1|bench get-app --branch would take the branch|no-branch: a branch named like the tag|no-branch https://github.com/x/app v0.1.0-ist.2
0|not published yet|tag-free: the registry says not found|PUBLISHED= INSPECT=$dir/inspect-missing tag-free ghcr.io/x/erp 16.61.0-28-ist2
1|did not answer|tag-free: the registry does not answer|PUBLISHED= INSPECT=$dir/inspect-down tag-free ghcr.io/x/erp 16.61.0-28-ist2
1|did not answer whether it has a branch|no-branch: the repository does not answer|HEADS= no-branch $dir/no-such-repository.git v0.1.0-ist.1
0|bankbote v0.15.0 in upstream v16.62.0-1: vat_transfer_accounts erfuellt|exit-status: a contribution upstream carries|DOCTYPES=$dir/dt exit-status v16.62.0-1 $dir/apps.json $dir/over.json
0|steuerbote v0.16.0 in upstream v16.62.0-1: receipts offen|exit-status: a contribution upstream lacks|DOCTYPES=$dir/dt exit-status v16.62.0-1 $dir/apps.json $dir/over.json
0|Ausstieg Ist: offen (upstream v16.62.0-1)|exit-status: one open, so the fork stays|DOCTYPES=$dir/dt exit-status v16.62.0-1 $dir/apps.json $dir/over.json
0|Ausstieg Ist: erfuellt (upstream v16.62.0-1)|exit-status: both carried, the fork can go|DOCTYPES=$dir/dt2 exit-status v16.62.0-1 $dir/apps.json $dir/over.json
1|is not readable|exit-status: a DocType file that is not readable|DOCTYPES=$dir/none exit-status v16.62.0-1 $dir/apps.json $dir/over.json
0|automatisierungsbote v0.11.3 in upstream v16.62.0-1: printed_names offen|exit-status: the field of a third replaced app that upstream does not have yet|DOCTYPES=$dir/dt exit-status v16.62.0-1 $dir/apps3.json $dir/over3.json
0|Ausstieg Ist: erfuellt (upstream v16.62.0-1)|exit-status: all three carried, the fork can go|DOCTYPES=$dir/dt2 exit-status v16.62.0-1 $dir/apps3.json $dir/over3.json
0|v0.18.0|pin-base: a tag on a test branch|pin-base "\$(cat $dir/p-tag)" refs/heads/test/x
0|v0.18.0|pin-base: a tag on fork|pin-base "\$(cat $dir/p-tag)" refs/heads/fork
0|v0.18.0|pin-base: a commit on a test branch|pin-base "\$(cat $dir/p-commit)" refs/heads/test/x
1|an image of the branch fork is built from tags|pin-base: a commit on fork|pin-base "\$(cat $dir/p-commit)" refs/heads/fork
1|no full commit|pin-base: a short commit|pin-base "\$(cat $dir/p-short)" refs/heads/test/x
1|not one of a release|pin-base: a commit without the version of a release|pin-base "\$(cat $dir/p-dev)" refs/heads/test/x
1|a tag and a commit|pin-base: a tag and a commit|pin-base "\$(cat $dir/p-both)" refs/heads/test/x
1|a branch is no pin|pin-base: a branch|pin-base "\$(cat $dir/p-branch)" refs/heads/test/x
0|keine zusaetzliche App|extra-status: an empty list names no app|extra-status v16.62.0-1 $dir/apps.json $dir/empty-extra.json
0|Ausstieg: https://github.com/encircle360-oss/bankbote in apps.json von upstream v16.62.0-1: erfuellt|extra-status: an added app upstream lists|extra-status v16.62.0-1 $dir/apps.json $dir/extra.json
0|Ausstieg: offen (upstream v16.62.0-1, 2 zusaetzliche Apps)|extra-status: one added app upstream lacks|extra-status v16.62.0-1 $dir/apps.json $dir/extra.json
0|runs for replaced or extra apps|compare-condition: the step Compare of fork-image.yml|compare-condition $workflow
1|not for replaced or extra apps|compare-condition: a step Compare only for replaced apps|compare-condition $dir/pins-only.yml
1|not for replaced or extra apps|compare-condition: the condition with && false added|compare-condition $dir/and-false.yml
0|runs for replaced or extra apps|compare-condition: both terms in the other order, in \${{ }}|compare-condition $dir/reversed.yml
0|stempelwerk https://github.com/codeministry-io/stempelwerk v0.2.1|extra-entries: one added app|extra-entries $dir/x-good.json $dir/up-apps.json $dir/over.json
0||extra-entries: an empty list|extra-entries $dir/empty-extra.json $dir/up-apps.json $dir/over.json
1|upstream's apps.json has an app named erpnext already|extra-entries: the name of an upstream app under another url|extra-entries $dir/x-upname.json $dir/up-apps.json $dir/over.json
1|steuerbote is a replaced app|extra-entries: the name of a replaced app|extra-entries $dir/x-replaced.json $dir/up-apps.json $dir/over.json
1|names stempelwerk twice|extra-entries: one app twice|extra-entries $dir/x-twice.json $dir/up-apps.json $dir/over.json
1|lists https://github.com/frappe/erpnext already|extra-entries: an url of upstream|extra-entries $dir/x-upurl.json $dir/up-apps.json $dir/over.json
1|main is no release tag|extra-entries: a branch instead of a tag|extra-entries $dir/x-branch.json $dir/up-apps.json $dir/over.json
1|has an app named frappe already|extra-entries: frappe itself|extra-entries $dir/x-frappe.json $dir/up-apps.json $dir/over.json
1|no JSON array|extra-entries: an object instead of an array|extra-entries $dir/object.json $dir/up-apps.json $dir/over.json
EOT
  rm -rf "$dir"
  return "$rc"
}

cmd="${1:-}"
[[ $# -gt 0 ]] && shift
case "$cmd" in
  compare) [[ $# -eq 5 ]] && compare "$@" ;;
  compare-condition) [[ $# -eq 1 ]] && compare-condition "$@" ;;
  extra-entries) [[ $# -eq 3 ]] && extra-entries "$@" ;;
  overrides) [[ $# -eq 2 ]] && overrides "$@" ;;
  pin-base) [[ $# -eq 2 ]] && pin-base "$@" ;;
  tag-free) [[ $# -eq 2 ]] && tag-free "$@" ;;
  no-branch) [[ $# -eq 2 ]] && no-branch "$@" ;;
  exit-status) [[ $# -eq 3 ]] && exit-status "$@" ;;
  extra-status) [[ $# -eq 3 ]] && extra-status "$@" ;;
  selftest) selftest ;;
  *) echo "usage: $0 compare <image> <reference> <name> <pins> <extras> | compare-condition <workflow> | extra-entries <extra-apps.json> <apps.json> <app-overrides.json> | overrides <suffix> <file> | pin-base <entry> <git ref> | tag-free <image> <tag> | no-branch <url> <tag> | exit-status <release> <apps.json> <overrides> | extra-status <release> <apps.json> <extra-apps.json> | selftest" >&2; exit 2 ;;
esac
