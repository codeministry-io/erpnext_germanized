# syntax=docker/dockerfile:1

# ERP-Germany: ERPNext 16 with HRMS and the German apps listed in apps.json.
#
# Based on images/custom/Containerfile of frappe_docker v4.2.0 (https://github.com/frappe/frappe_docker),
# MIT License, Copyright (c) 2017 Frappe Technologies Pvt. Ltd., see LICENSES/frappe_docker.MIT.txt.
# Changed against upstream:
# - the first FROM names its image literally and pins it by digest, so Dependabot can update it;
#   PYTHON_VERSION and DEBIAN_BASE stay as ARGs, and the tests fail when they disagree with that FROM
# - FRAPPE_BRANCH defaults to a release tag instead of the branch version-16, so the ARG defaults pin
#   every version
# - Ghostscript is installed in the base stage
# - the entrypoints and the nginx template are fetched from the same frappe_docker release and checked
#   against their SHA-256, because this repository does not carry frappe_docker's resources directory
# - the wkhtmltopdf package of each architecture is checked against its SHA-256 from
#   WKHTMLTOPDF_SHA256_AMD64 or WKHTMLTOPDF_SHA256_ARM64
# - OCI labels
# - a RUN of its own in the base stage starts Chromium without font hinting: the binary moves aside for a script that
#   adds --font-render-hinting=none and the parent-death signal
# - apps.json comes in through a bind mount instead of a build secret, split by the stage app-lists into core.json
#   and own.json, so that BuildKit keys the cache on the pins; CACHE_BUST is gone. builder runs bench init with
#   core.json, every app but those of OWN_APPS in erp_germany_tools/apps.py
# - builder writes the dependencies of Frappe's pyproject.toml as constraints and names them in UV_CONSTRAINT, so
#   that no app installed after Frappe moves a package past Frappe's range (erp_germany_tools/constraints.py)
# - the stage core prunes and moves the bench of builder as the image takes it. The stage own-requirements lists the
#   Python requirements of the apps of own.json from their pyproject.toml (erp_germany_tools/own_dependencies.py),
#   and the stage own-deps installs them on the bench of core from that list alone and keeps only what they add,
#   change or remove (python -m erp_germany_tools bench-delta). The stage own adds the apps of own.json to the bench
#   of builder with these requirements, with bench get-app and one bench build, and keeps only what the apps add,
#   change or remove against own-deps. backend copies the bench of core in one layer and the two differences in
#   small layers after it, first the requirements, then the apps, and the instructions of backend that do not depend
#   on the apps come before the bench, so that a release that changes only an app of OWN_APPS changes only the
#   small layer of the apps' code and assets, and the layer of the requirements only when these change
# - RUNs of their own in the stages core and own remove the Node.js packages that nothing loads after the build:
#   the node_modules of the frontends inside the apps and the build tools in node_modules of each app, among them
#   the esbuild binaries; Socket.IO with what it requires, the libraries the browser loads from
#   /assets/<app>/node_modules and what saving a Website Theme needs stay (erp_germany_tools/node_modules.py). The same
#   RUNs move the assets out of sites/assets, which upstream does in backend
# - the stage debian-updates lists the updates Debian has for the packages of base, and backend installs them in
#   a layer of their own; the publishing builds run that stage without the cache instead of base
# - a RUN of its own in the stage own installs the app erp_germany of this repository, its pyproject.toml and its
#   package erp_germany from the build context, like bench get-app installs an app, and the stage backend sets ERP_GERMANY_VERSION to the
#   version of the label org.opencontainers.image.version, which the app shows
# - the ENTRYPOINT runs image/erp-germany-entrypoint.sh of this repository after frappe_docker's entrypoint.sh, which
#   execs it with the command: for the web server it runs Frappe's Flow server next to gunicorn, every other command
#   it execs unchanged; the stages core and own create the directory flow-server of the bench, which holds the
#   socket of the Flow server
# The upstream instructions are otherwise unchanged; hadolint findings in them are ignored per instruction
# with the reason, so the next upstream release can be compared line by line.
#
# The recipe itself, the repository erp-germany, is Apache-2.0, apart from this Containerfile, which
# stays MIT like its upstream. The label org.opencontainers.image.licenses joins that license with those of
# the software in the image: Frappe (MIT), ERPNext, HRMS, erpnext_germany, erpnext_datev and banking
# (GPL-3.0-only), eu_einvoice and erpnext_pdf-on-submit (GPL-3.0-or-later), Insights and CRM (AGPL-3.0-only),
# Steuerbote, Briefbote, Bankbote, Forderungsbote, Versandbote, Kanzleibote and Automatisierungsbote
# (AGPL-3.0-or-later), and the app erp_germany of this repository (Apache-2.0). The Python, Node.js and Debian
# packages underneath keep their own licenses.

# The stages switch to the frappe user (uid 1000, gid 0) by name like the frappe images do, so the image
# behaves the same under their compose files and Helm chart.
# hadolint global ignore=DL3066

ARG PYTHON_VERSION=3.14
ARG DEBIAN_BASE=trixie
FROM python:3.14-slim-trixie@sha256:9aaa474097d094040649f2162a627c0049b408f52138d980916788d80f04802f AS base

# ADD --chmod gives the directories it creates the mode of the file, which would lock the frappe user out.
RUN mkdir -p /templates/nginx /etc/nginx/snippets
ADD --checksum=sha256:a9b2b15922fcff718957aca461a16b410dce11a55ab105ce498a4352f61b03ce --chmod=644 \
  https://raw.githubusercontent.com/frappe/frappe_docker/v4.2.0/resources/core/nginx/nginx-template.conf \
  /templates/nginx/frappe.conf.template
ADD --checksum=sha256:be48a5529598e418db2c33c663a8f662579d22d9910219a9cf4a60b3ebc06d73 --chmod=755 \
  https://raw.githubusercontent.com/frappe/frappe_docker/v4.2.0/resources/core/nginx/nginx-entrypoint.sh \
  /usr/local/bin/nginx-entrypoint.sh
ADD --checksum=sha256:ccb615012f1a7c8592041535a74aa014ef089d66c7ef5800b2a180321a8b0ec8 --chmod=644 \
  https://raw.githubusercontent.com/frappe/frappe_docker/v4.2.0/resources/core/nginx/security_headers.conf \
  /etc/nginx/snippets/security_headers.conf

ARG WKHTMLTOPDF_VERSION=0.12.6.1-3
ARG WKHTMLTOPDF_DISTRO=bookworm
# The SHA-256 of the packages of this version and distribution, taken from the downloaded packages because
# the release publishes none; they change with WKHTMLTOPDF_VERSION and WKHTMLTOPDF_DISTRO.
ARG WKHTMLTOPDF_SHA256_AMD64=98ba0d157b50d36f23bd0dedf4c0aa28c7b0c50fcdcdc54aa5b6bbba81a3941d
ARG WKHTMLTOPDF_SHA256_ARM64=b6606157b27c13e044d0abbe670301f88de4e1782afca4f9c06a5817f3e03a9c
ARG INSTALL_CHROMIUM=true

ARG NODE_VERSION=24
ENV NVM_DIR=/home/frappe/.nvm
ENV NVM_SYMLINK_CURRENT=true
ENV PATH=${NVM_DIR}/current/bin/:${PATH}

# This instruction is upstream's apart from the checksum of the wkhtmltopdf package: Debian packages unpinned
# from trixie, frappe-bench and yarn unpinned from their registries, wkhtmltopdf with its recommended
# packages, the nvm installer piped into bash and the build arguments unquoted.
# hadolint ignore=DL3008,DL3013,DL3015,DL3016,DL3042,DL4006,SC2086
RUN useradd -u 1000 -g 0 -d /home/frappe -ms /bin/bash frappe \
    && apt-get update \
    && apt-get install --no-install-recommends -y \
    ca-certificates \
    curl \
    git \
    vim \
    nginx \
    gettext-base \
    file \
    # weasyprint dependencies
    libpango-1.0-0 \
    libharfbuzz0b \
    libpangoft2-1.0-0 \
    libpangocairo-1.0-0 \
    # For backups
    restic \
    gpg \
    # MariaDB
    mariadb-client \
    less \
    # Postgres
    libpq-dev \
    postgresql-client \
    # For healthcheck
    wait-for-it \
    jq \
    # For MIME type detection
    media-types \
    # eu_einvoice converts ZUGFeRD PDFs to PDF/A-3 with Ghostscript and skips that silently without it
    ghostscript \
    && . /etc/os-release \
    && if [ "$VERSION_CODENAME" = "trixie" ]; then \
        apt-get install --no-install-recommends -y tzdata-legacy; \
    fi \
    # NodeJS
    && mkdir -p ${NVM_DIR} \
    && curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.6/install.sh | bash \
    && . ${NVM_DIR}/nvm.sh \
    && nvm install ${NODE_VERSION} \
    && nvm use ${NODE_VERSION} \
    && npm install -g yarn \
    && corepack enable pnpm \
    && nvm alias default ${NODE_VERSION} \
    && rm -rf ${NVM_DIR}/.cache \
    && echo 'export NVM_DIR="/home/frappe/.nvm"' >>/home/frappe/.bashrc \
    && echo '[ -s "$NVM_DIR/nvm.sh" ] && \. "$NVM_DIR/nvm.sh"  # This loads nvm' >>/home/frappe/.bashrc \
    && echo '[ -s "$NVM_DIR/bash_completion" ] && \. "$NVM_DIR/bash_completion"  # This loads nvm bash_completion' >>/home/frappe/.bashrc \
    # Install wkhtmltopdf with patched qt
    && if [ "$(uname -m)" = "aarch64" ]; then export ARCH=arm64; fi \
    && if [ "$(uname -m)" = "x86_64" ]; then export ARCH=amd64; fi \
    && downloaded_file=wkhtmltox_${WKHTMLTOPDF_VERSION}.${WKHTMLTOPDF_DISTRO}_${ARCH}.deb \
    && curl -sLO https://github.com/wkhtmltopdf/packaging/releases/download/$WKHTMLTOPDF_VERSION/$downloaded_file \
    && if [ "$ARCH" = "amd64" ]; then checksum=$WKHTMLTOPDF_SHA256_AMD64; fi \
    && if [ "$ARCH" = "arm64" ]; then checksum=$WKHTMLTOPDF_SHA256_ARM64; fi \
    && echo "$checksum  $downloaded_file" | sha256sum --check --strict \
    && apt-get install -y ./$downloaded_file \
    && rm $downloaded_file \
    # Chromium
    && if [ "$INSTALL_CHROMIUM" != "false" ]; then \
        DEBIAN_FRONTEND=noninteractive apt-get install --no-install-recommends -y \
        chromium-headless-shell; \
    fi \
    # Clean up
    && rm -rf /var/lib/apt/lists/* \
    && rm -fr /etc/nginx/sites-enabled/default \
    && mkdir -p /etc/nginx/snippets \
    && pip3 install frappe-bench \
    # Fixes for non-root nginx and logs to stdout
    && sed -i '/user www-data/d' /etc/nginx/nginx.conf \
    && ln -sf /dev/stdout /var/log/nginx/access.log && ln -sf /dev/stderr /var/log/nginx/error.log \
    && touch /run/nginx.pid \
    # OpenShift and arbitrary UID compatibility (GID 0 & group writable)
    && chgrp -R 0 /home/frappe /etc/nginx /var/log/nginx /var/lib/nginx /run \
    && chmod -R g=u /home/frappe /etc/nginx /var/log/nginx /var/lib/nginx /run \
    && chmod 755 /usr/local/bin/nginx-entrypoint.sh \
    && chmod 644 /templates/nginx/frappe.conf.template

# Not in frappe_docker: headless Chromium lays text out with font hinting unless told otherwise, which moves every
# glyph of an embedded web font such as Inter to whole pixels and spaces the letters of a PDF unevenly. Frappe starts
# the binary of chromium_path with flags of its own and takes no others, so the binary moves aside (dpkg-divert) for
# a script at its path that adds --font-render-hinting=none. setpriv gives Chromium the parent-death signal: Frappe
# finds the Chromium of a dead worker by the path of chromium_path, which now names the script.
# hadolint ignore=SC2016
RUN if [ -e /usr/lib/chromium/chromium-headless-shell ]; then \
      dpkg-divert --quiet --local --rename --add \
        --divert /usr/lib/chromium/chromium-headless-shell.real /usr/lib/chromium/chromium-headless-shell \
      && printf '%s\n' '#!/bin/sh' \
        'exec setpriv --pdeathsig KILL /usr/lib/chromium/chromium-headless-shell.real --font-render-hinting=none "$@"' \
        > /usr/lib/chromium/chromium-headless-shell \
      && chmod 755 /usr/lib/chromium/chromium-headless-shell; \
    fi


# Not in frappe_docker: the Debian packages that have updates since the stage base was built, one name=version per
# line, empty without updates. The publishing builds run this stage without the cache, so every release takes the
# updates that Debian has; base itself and the bench on top of it stay as they are in the cache, and the stage
# backend installs the updates in a layer of their own, which changes only when this list does.
FROM base AS debian-updates

RUN apt-get update \
    && apt-get --simulate --with-new-pkgs upgrade > /tmp/apt-plan \
    && sed -n 's/^Inst \([^ ]*\) .*(\([^ ]*\) .*/\1=\2/p' /tmp/apt-plan > /debian-updates \
    && rm -rf /var/lib/apt/lists/* /tmp/apt-plan

# Not in frappe_docker: apps.json split in two, core.json with every app but those of OWN_APPS in
# erp_germany_tools/apps.py and own.json with these. The stages builder and own mount one file each, and BuildKit keys
# their cache on its content, so a new pin of an app of OWN_APPS builds only the stage own again.
FROM base AS app-lists

WORKDIR /opt/tools
RUN --mount=type=bind,source=apps.json,target=/opt/tools/apps.json \
  --mount=type=bind,source=erp_germany_tools,target=/opt/tools/erp_germany_tools \
  PYTHONDONTWRITEBYTECODE=1 python3 -m erp_germany_tools split-apps --out /opt/app-lists

# Not in frappe_docker: the Python requirements of the apps of own.json, from [project] dependencies of the
# pyproject.toml at each pin, which the clone fetches like builder fetches the one of Frappe, in one file, sorted and
# each once. This step runs again with every pin; the stage own-deps installs from its file alone, so that BuildKit
# keys the layer of the requirements on the list and a release of an own app with the same requirements keeps it.
FROM base AS own-requirements

# The pins have the form <tag>@<url> and contain no blanks, so the list is split into words on purpose.
# hadolint ignore=SC2046
RUN --mount=type=bind,from=app-lists,source=/opt/app-lists/own.json,target=/opt/frappe/own.json \
  --mount=type=bind,source=erp_germany_tools/__init__.py,target=/opt/tools/erp_germany_tools/__init__.py \
  --mount=type=bind,source=erp_germany_tools/own_dependencies.py,target=/opt/tools/erp_germany_tools/own_dependencies.py \
  mkdir -p /opt/own-requirements /tmp/pyprojects && \
  count=0 && \
  for pin in $(jq --raw-output '.[] | .branch + "@" + .url' /opt/frappe/own.json); do \
    count=$((count + 1)) && \
    git clone --quiet --depth=1 --filter=blob:none --no-checkout --branch="${pin%%@*}" "${pin#*@}" /tmp/app && \
    git -C /tmp/app show HEAD:pyproject.toml > "/tmp/pyprojects/${count}.toml" && \
    rm -rf /tmp/app || exit 1; \
  done && \
  if [ "${count}" -gt 0 ]; then \
    PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/opt/tools \
    python3 -m erp_germany_tools.own_dependencies /tmp/pyprojects/*.toml > /opt/own-requirements/requirements.txt; \
  else \
    : > /opt/own-requirements/requirements.txt; \
  fi && \
  rm -rf /tmp/pyprojects && \
  cat /opt/own-requirements/requirements.txt


FROM base AS builder

# This instruction is upstream's: the build dependencies come unpinned from trixie.
# hadolint ignore=DL3008
RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install --no-install-recommends -y \
    # For frappe framework
    wget \
    #for building arm64 binaries
    libcairo2-dev \
    libpango1.0-dev \
    libjpeg-dev \
    libgif-dev \
    librsvg2-dev \
    # For psycopg2
    libpq-dev \
    # Other
    libffi-dev \
    liblcms2-dev \
    libldap2-dev \
    libmariadb-dev \
    libsasl2-dev \
    libtiff-dev \
    libwebp-dev \
    pkg-config \
    redis-tools \
    rlwrap \
    tk8.6-dev \
    cron \
    # For pandas
    gcc \
    build-essential \
    libbz2-dev \
    && rm -rf /var/lib/apt/lists/*

USER frappe

ARG FRAPPE_BRANCH=v16.68.0
ARG FRAPPE_PATH=https://github.com/frappe/frappe

# Not in frappe_docker: bench installs every app with a uv pip install of its own, which resolves only the
# requirements of that app and can move a package that Frappe pins past Frappe's range. The dependencies of
# Frappe's pyproject.toml at FRAPPE_BRANCH become the constraints of every uv pip install in this stage and in
# the stages core and own, which start from it; the image itself does not take them. The clone fetches no file
# but pyproject.toml, and the tool comes in through a bind mount of its two files, so that only a change of these
# or of the pin of Frappe runs the step again.
RUN --mount=type=bind,source=erp_germany_tools/__init__.py,target=/opt/tools/erp_germany_tools/__init__.py \
  --mount=type=bind,source=erp_germany_tools/constraints.py,target=/opt/tools/erp_germany_tools/constraints.py \
  git clone --quiet --depth=1 --filter=blob:none --no-checkout --branch="${FRAPPE_BRANCH}" "${FRAPPE_PATH}" \
    /tmp/frappe && \
  git -C /tmp/frappe show HEAD:pyproject.toml > /tmp/frappe-pyproject.toml && \
  PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/opt/tools \
  python3 -m erp_germany_tools.constraints /tmp/frappe-pyproject.toml > /home/frappe/frappe-constraints.txt && \
  rm -rf /tmp/frappe /tmp/frappe-pyproject.toml
ENV UV_CONSTRAINT=/home/frappe/frappe-constraints.txt

# Apply group permissions after app installation and cleanup, before the runtime COPY.
# This instruction is upstream's apart from the source of apps.json, which is core.json from the stage app-lists
# instead of a build secret: it changes into the bench directory that bench init has just created and removes the
# .git paths of the apps, which contain no blanks, through a pipe.
# hadolint ignore=DL3003,DL4006,SC2038
RUN --mount=type=bind,from=app-lists,source=/opt/app-lists/core.json,target=/opt/frappe/apps.json \
  export APP_INSTALL_ARGS="" && \
  if [ -f /opt/frappe/apps.json ] && [ -s /opt/frappe/apps.json ]; then \
    export APP_INSTALL_ARGS="--apps_path=/opt/frappe/apps.json"; \
  fi && \
  bench init ${APP_INSTALL_ARGS}\
    --frappe-branch=${FRAPPE_BRANCH} \
    --frappe-path=${FRAPPE_PATH} \
    --no-procfile \
    --no-backups \
    --skip-redis-config-generation \
    --verbose \
    /home/frappe/frappe-bench && \
  cd /home/frappe/frappe-bench && \
  echo "{}" > sites/common_site_config.json && \
  find apps -mindepth 1 -path "*/.git" | xargs rm -fr && \
  chmod -R g=u /home/frappe/frappe-bench

# Not in frappe_docker: the bench of the stage builder as the image takes it. After the build only Socket.IO, the
# Website Theme compiler and the libraries the browser loads from /assets/<app>/node_modules need Node.js
# packages; the compilers, bundlers and esbuild binaries around them would only be scanned and reported. The
# assets move from sites/assets to the bench, where they belong to the image and not to the volume sites, and the
# directory flow-server of the bench holds the socket of Frappe's Flow server: a named volume mounted there takes
# owner and mode from it. The tool comes in through a bind mount of its two files, so that only a change of these
# runs the step again.
FROM builder AS core

WORKDIR /home/frappe/frappe-bench
RUN --mount=type=bind,source=erp_germany_tools/__init__.py,target=/opt/tools/erp_germany_tools/__init__.py \
  --mount=type=bind,source=erp_germany_tools/node_modules.py,target=/opt/tools/erp_germany_tools/node_modules.py \
  PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/opt/tools \
  python3 -m erp_germany_tools.node_modules /home/frappe/frappe-bench && \
  cp -r sites/assets assets && \
  rm -rf sites/assets && \
  mkdir -m 775 flow-server

# Not in frappe_docker: the Python requirements of the apps of OWN_APPS on top of the bench of core, installed under
# Frappe's constraints, which core inherits from builder, like bench get-app installs them. The installation reads
# the list of the stage own-requirements and neither the pins nor the tools, so a release of an own app with the
# same requirements finds it in the cache. bench-delta then copies what it adds to the bench of core or changes in
# it to /home/frappe/own-deps/bench and lists what it removes, such as an older version of a package that an own
# app pins, in /home/frappe/own-deps/removed; that is all the image takes from this stage. The group permissions go
# only to what the installation creates or changes.
FROM core AS own-deps

WORKDIR /home/frappe/frappe-bench
RUN --mount=type=bind,from=own-requirements,source=/opt/own-requirements/requirements.txt,target=/opt/own-requirements.txt \
  touch /tmp/own-start && \
  if [ -s /opt/own-requirements.txt ]; then \
    uv pip install --no-cache --requirements /opt/own-requirements.txt --python env/bin/python; \
  fi && \
  find /home/frappe/frappe-bench -cnewer /tmp/own-start ! -type l -exec chmod g=u {} + && \
  rm /tmp/own-start

RUN --mount=type=bind,source=erp_germany_tools,target=/opt/tools/erp_germany_tools \
  --mount=type=bind,from=core,source=/home/frappe/frappe-bench,target=/opt/core \
  PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/opt/tools \
  python3 -m erp_germany_tools bench-delta /opt/core /home/frappe/frappe-bench /home/frappe/own-deps

# Not in frappe_docker: the apps of OWN_APPS on top of the bench of the stage builder with the requirements of
# own-deps, with their assets built like bench init builds them, pruned and moved like in the stage core.
# bench-delta then copies what this bench adds to the one of own-deps or changes in it to /home/frappe/own/bench
# and lists what it removes in /home/frappe/own/removed; that is all the image takes from this stage.
FROM builder AS own

WORKDIR /home/frappe/frappe-bench

# The requirements exactly as own-deps installed them, so that bench get-app finds them installed and what this
# stage adds to the bench of own-deps is the code and the assets of the apps.
RUN --mount=type=bind,from=own-deps,source=/home/frappe/own-deps/removed,target=/tmp/own-deps-removed \
  xargs --no-run-if-empty --delimiter='\n' --arg-file=/tmp/own-deps-removed rm -rf --
COPY --from=own-deps --chown=frappe:0 /home/frappe/own-deps/bench/ /home/frappe/frappe-bench/

# The pins have the form <tag>@<url> and contain no blanks, so the list is split into words on purpose. bench
# writes sites/apps.txt in no particular order; the name of an app is the line that its get-app adds. The group
# permissions go only to what this step creates or changes, as a chmod of the whole bench would copy every file
# of the stage builder into this layer.
# hadolint ignore=SC2046
RUN --mount=type=bind,from=app-lists,source=/opt/app-lists/own.json,target=/opt/frappe/own.json \
  touch /tmp/own-start && \
  own_apps="" && \
  for pin in $(jq --raw-output '.[] | .branch + "@" + .url' /opt/frappe/own.json); do \
    cp sites/apps.txt /tmp/apps-before.txt && \
    bench get-app --skip-assets --branch "${pin%%@*}" "${pin#*@}" && \
    app=$(grep --invert-match --line-regexp --fixed-strings --file=/tmp/apps-before.txt sites/apps.txt) && \
    own_apps="${own_apps:+${own_apps},}${app}"; \
  done && \
  rm -f /tmp/apps-before.txt && \
  if [ -n "${own_apps}" ]; then bench build --apps "${own_apps}"; fi && \
  find apps -mindepth 2 -maxdepth 2 -name .git -exec rm -rf {} + && \
  find /home/frappe/frappe-bench -cnewer /tmp/own-start ! -type l -exec chmod g=u {} + && \
  rm /tmp/own-start

# Not in frappe_docker: the app erp_germany of this repository, which shows inside ERPNext that the site runs
# ERP-Germany, from the build context instead of a repository, after the apps of OWN_APPS, so that a change of it
# builds only this step and the next again. The repository root is the app, as bench get-app expects it; only its
# pyproject.toml and its package erp_germany go into the folder apps/erp_germany, none of the tools, tests, docs or
# workflows of the repository. It is installed the way bench get-app installs an app: the folder under apps, its
# package in editable mode in the environment of the bench, its line in sites/apps.txt and its entry in the manifest
# sites/apps.json, without a branch because the folder is no git repository, then its assets. The metadata setuptools
# leaves next to the package while installing it goes; the installed metadata is in the environment.
# The jq program reads $version from --arg, not from the shell.
# hadolint ignore=SC2016
RUN --mount=type=bind,source=pyproject.toml,target=/opt/erp_germany/pyproject.toml \
  --mount=type=bind,source=erp_germany,target=/opt/erp_germany/erp_germany \
  touch /tmp/own-start && \
  cp -r /opt/erp_germany apps/erp_germany && \
  find apps/erp_germany -name __pycache__ -prune -exec rm -rf {} + && \
  uv pip install --quiet --no-cache --editable apps/erp_germany --python env/bin/python && \
  rm -rf apps/erp_germany/erp_germany.egg-info && \
  if [ -n "$(tail -c 1 sites/apps.txt)" ]; then echo >> sites/apps.txt; fi && \
  echo erp_germany >> sites/apps.txt && \
  version=$(env/bin/python -c "import erp_germany; print(erp_germany.__version__)") && \
  jq --arg version "${version}" \
    '. + {erp_germany: {is_repo: false, resolution: {commit_hash: null, branch: null}, required: [], idx: (length + 1), version: $version}}' \
    sites/apps.json > /tmp/apps.json && \
  mv /tmp/apps.json sites/apps.json && \
  bench build --apps erp_germany && \
  find /home/frappe/frappe-bench -cnewer /tmp/own-start ! -type l -exec chmod g=u {} + && \
  rm /tmp/own-start

RUN --mount=type=bind,source=erp_germany_tools,target=/opt/tools/erp_germany_tools \
  --mount=type=bind,from=own-deps,source=/home/frappe/frappe-bench,target=/opt/base \
  PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/opt/tools \
  python3 -m erp_germany_tools.node_modules /home/frappe/frappe-bench && \
  cp -r sites/assets assets && \
  rm -rf sites/assets && \
  mkdir -m 775 flow-server && \
  PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/opt/tools \
  python3 -m erp_germany_tools bench-delta /opt/base /home/frappe/frappe-bench /home/frappe/own

FROM base AS backend

# Not in frappe_docker: the updates that the stage debian-updates lists, with the modified configuration of nginx
# kept and the group permissions of base applied again; the layer stays empty without updates.
RUN --mount=type=bind,from=debian-updates,source=/debian-updates,target=/tmp/debian-updates \
  if [ -s /tmp/debian-updates ]; then \
    apt-get update \
    && xargs --arg-file=/tmp/debian-updates \
      env DEBIAN_FRONTEND=noninteractive apt-get install --no-install-recommends -y \
      -o Dpkg::Options::=--force-confold \
    && rm -rf /var/lib/apt/lists/* \
    && chgrp -R 0 /etc/nginx /var/log/nginx /var/lib/nginx /run \
    && chmod -R g=u /etc/nginx /var/log/nginx /var/lib/nginx /run; \
  fi

# This entrypoint script link build assets of the image to the mounted sites volume at container initialization
ADD --checksum=sha256:bb850ec1e13cccf326c8fdc9bb64a4b90c219d7f39295481822207251f25aebd --chmod=755 \
  https://raw.githubusercontent.com/frappe/frappe_docker/v4.2.0/resources/core/main-entrypoint.sh \
  /usr/local/bin/entrypoint.sh
RUN chmod 755 /usr/local/bin/entrypoint.sh

ADD --checksum=sha256:194a7225d6fb0a49dc0591d1ac450e3ff8060b93ee4a47be503ef40e61bbb48a --chmod=755 \
  https://raw.githubusercontent.com/frappe/frappe_docker/v4.2.0/resources/core/start.sh \
  /usr/local/bin/start.sh
RUN chmod 755 /usr/local/bin/start.sh

# Not in frappe_docker: the entrypoint of this repository, which frappe_docker's entrypoint.sh runs with the command.
COPY --chmod=755 image/erp-germany-entrypoint.sh /usr/local/bin/erp-germany-entrypoint.sh

USER frappe

# The bench comes last, the part that changes with the apps of OWN_APPS in the last layers: a release that changes
# only these apps leaves every layer before them as it is, and the layer of their requirements as long as these stay.
COPY --from=core --chown=frappe:0 /home/frappe/frappe-bench /home/frappe/frappe-bench

WORKDIR /home/frappe/frappe-bench

# Keep the COPY destination group-writable
RUN chmod g=u /home/frappe/frappe-bench

# Not in frappe_docker: what the requirements of the apps of OWN_APPS remove from the bench of core, such as an
# older version of a package that one of them pins, and what they add or change, from the stage own-deps.
RUN --mount=type=bind,from=own-deps,source=/home/frappe/own-deps/removed,target=/tmp/own-deps-removed \
  xargs --no-run-if-empty --delimiter='\n' --arg-file=/tmp/own-deps-removed rm -rf --
COPY --from=own-deps --chown=frappe:0 /home/frappe/own-deps/bench/ /home/frappe/frappe-bench/

# Not in frappe_docker: what the apps of OWN_APPS remove from that bench, usually nothing, and what they add or
# change, their code and assets, from the stage own.
RUN --mount=type=bind,from=own,source=/home/frappe/own/removed,target=/tmp/own-removed \
  xargs --no-run-if-empty --delimiter='\n' --arg-file=/tmp/own-removed rm -rf --
COPY --from=own --chown=frappe:0 /home/frappe/own/bench/ /home/frappe/frappe-bench/

VOLUME [ \
  "/home/frappe/frappe-bench/sites", \
  "/home/frappe/frappe-bench/logs" \
]

# Declared after the last RUN, so a new version only changes the labels and no layer is rebuilt.
ARG PYTHON_VERSION
ARG DEBIAN_BASE
ARG VERSION=dev
LABEL org.opencontainers.image.title="ERP-Germany" \
  org.opencontainers.image.description="ERPNext 16 for German companies, with HRMS and German apps for accounting, e-invoicing, banking and ELSTER" \
  org.opencontainers.image.source="https://github.com/encircle360-oss/erp-germany" \
  org.opencontainers.image.url="https://github.com/encircle360-oss/erp-germany" \
  org.opencontainers.image.documentation="https://github.com/encircle360-oss/erp-germany#readme" \
  org.opencontainers.image.vendor="encircle360 GmbH" \
  org.opencontainers.image.authors="encircle360 GmbH and contributors <oss@encircle360.com>" \
  org.opencontainers.image.licenses="Apache-2.0 AND MIT AND GPL-3.0-only AND GPL-3.0-or-later AND AGPL-3.0-only AND AGPL-3.0-or-later" \
  org.opencontainers.image.version="${VERSION}" \
  org.opencontainers.image.base.name="docker.io/library/python:${PYTHON_VERSION}-slim-${DEBIAN_BASE}"

# Not in frappe_docker: the version of the label for the app erp_germany, which shows it in the workspace ERP-Germany.
ENV ERP_GERMANY_VERSION=${VERSION}

ENTRYPOINT ["/usr/local/bin/entrypoint.sh", "/usr/local/bin/erp-germany-entrypoint.sh"]

CMD ["start.sh"]
