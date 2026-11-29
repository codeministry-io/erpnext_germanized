#!/usr/bin/env bash
# Entrypoint of erpnext_germanized: frappe_docker's entrypoint.sh links the assets and then runs this script with
# the command of the container.
#
# The web server, gunicorn or start.sh, gets Frappe's Flow server next to it: this script stays PID 1, runs the web
# server and a keeper of the Flow server as its children, passes signals on to the web server and ends with its exit
# status. Every other command runs as it is, through exec, and so does the web server in a bench without Flow or with
# GERMANIZED_FLOW_SERVER=off.
#
# gunicorn must not be PID 1 next to other processes: its master reaps any child, counts it as a worker and stops the
# web server when one exits with status 3 or 4, and every orphan of the container becomes a child of PID 1. bash as
# PID 1 reaps them without such a meaning.
set -euo pipefail

readonly BENCH=/home/frappe/frappe-bench
readonly COMMON_SITE_CONFIG=$BENCH/sites/common_site_config.json
# The keeper waits before each restart, twice as long as before up to MAX_DELAY, and starts at FIRST_DELAY again
# after a run of at least STABLE_RUN seconds.
readonly FIRST_DELAY=1
readonly MAX_DELAY=60
readonly STABLE_RUN=60
readonly CONFIG_POLL=5
# Well below the 10 seconds docker stop waits, so that a Flow server that hangs cannot cost the web server its
# graceful stop; the keeper itself gets a little longer, as it stops the Flow server first.
readonly STOP_TIMEOUT=5
readonly KEEPER_STOP_TIMEOUT=7

log() {
	printf 'flow-server keeper: %s\n' "$*" >&2
}

is_web_server() {
	case "${1##*/}" in
	gunicorn | start.sh) return 0 ;;
	*) return 1 ;;
	esac
}

flow_server_wanted() {
	case "${GERMANIZED_FLOW_SERVER:-on}" in
	on) [[ -x $BENCH/env/bin/flow ]] ;;
	off) return 1 ;;
	*)
		log "GERMANIZED_FLOW_SERVER is ${GERMANIZED_FLOW_SERVER@Q}, not on or off; the Flow server is not started"
		return 1
		;;
	esac
}

# The configurator of docker compose and the configure job of the Helm chart write the database and Redis into
# common_site_config.json, possibly after the web server has started; bench flow-server serve writes into the same
# file and needs redis_queue for the events of its sessions.
bench_is_configured() {
	jq -e '(.db_host // "") != "" and (.redis_queue // "") != ""' "$COMMON_SITE_CONFIG" >/dev/null 2>&1
}

# Ends the current child, after the given number of seconds by force.
stop_child() {
	local tenths
	kill -TERM "$child" 2>/dev/null || return 0
	for ((tenths = 0; tenths < $1 * 10; tenths++)); do
		kill -0 "$child" 2>/dev/null || return 0
		sleep 0.1
	done
	kill -KILL "$child" 2>/dev/null || true
}

# Waits for the current child and leaves its exit status in child_status; once stopping is set, it ends the child
# within the given number of seconds. A signal interrupts wait, so it is repeated until the child is gone; bash keeps
# the status of a child that it has reaped in the meantime.
wait_for_child() {
	while kill -0 "$child" 2>/dev/null; do
		if [[ -n $stopping ]]; then
			stop_child "$1"
		else
			wait "$child" || true
		fi
	done
	child_status=0
	wait "$child" || child_status=$?
}

# Sleeps in a child, so that the keeper can stop during the pause.
pause() {
	sleep "$1" &
	child=$!
	wait_for_child "$STOP_TIMEOUT"
}

keep_flow_server() {
	stopping=""
	child=""
	trap 'stopping=1' TERM
	cd "$BENCH"
	if ! bench_is_configured; then
		log "waiting for db_host and redis_queue in $COMMON_SITE_CONFIG"
		until bench_is_configured; do
			pause "$CONFIG_POLL"
			[[ -z $stopping ]] || return 0
		done
	fi
	if ! bench flow-server --help >/dev/null 2>&1; then
		log "bench has no command flow-server; the Flow server is not started"
		return 0
	fi
	local delay=$FIRST_DELAY started
	while [[ -z $stopping ]]; do
		# Frappe checks a daemon.pid it finds with ps, which the image does not have; the file can only name the
		# Flow server this keeper started before, which has ended.
		rm -f "$BENCH/flow-server/daemon.pid"
		log "starting the Flow server with bench flow-server serve"
		started=$SECONDS
		FLOW_SERVER_MANAGER=supervisor bench flow-server serve &
		child=$!
		wait_for_child "$STOP_TIMEOUT"
		if [[ -n $stopping ]]; then
			log "the Flow server stopped with status $child_status"
			return 0
		fi
		if ((SECONDS - started >= STABLE_RUN)); then
			delay=$FIRST_DELAY
		fi
		log "the Flow server exited with status $child_status, restarting it in $delay s"
		pause "$delay"
		delay=$((delay * 2 > MAX_DELAY ? MAX_DELAY : delay * 2))
	done
}

if (($# == 0)); then
	exit 0
fi
if ! is_web_server "$1" || ! flow_server_wanted; then
	exec "$@"
fi

stopping=""
child=""
web=""
keeper=""
stop_signal=""
forward() {
	if [[ -n $web ]]; then
		kill -s "$1" "$web" 2>/dev/null || true
	fi
}
stop_both() {
	stop_signal=$1
	forward "$1"
	if [[ -n $keeper ]]; then
		kill -TERM "$keeper" 2>/dev/null || true
	fi
}
# Set before the children start, as PID 1 drops a signal it has no trap for.
for signal in HUP USR1 USR2 WINCH TTIN TTOU; do
	# shellcheck disable=SC2064 # the signal is fixed when the trap is set
	trap "forward $signal" "$signal"
done
for signal in TERM INT QUIT; do
	# shellcheck disable=SC2064
	trap "stop_both $signal" "$signal"
done

"$@" &
web=$!
keep_flow_server &
keeper=$!
if [[ -n $stop_signal ]]; then
	stop_both "$stop_signal"
fi

while kill -0 "$web" 2>/dev/null; do
	wait "$web" || true
done
status=0
wait "$web" || status=$?

child=$keeper
stopping=1
wait_for_child "$KEEPER_STOP_TIMEOUT"
exit "$status"
