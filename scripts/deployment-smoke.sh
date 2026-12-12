#!/usr/bin/env bash
# Requires a disposable PostgreSQL service and one profile's binaries and example.
set -euo pipefail
umask 077
: "${DATABASE_URL:?}" "${PG_CONTAINER:?}"
scratch=$(mktemp -d)
pids=()
trap 'for pid in "${pids[@]}"; do kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true; done; rm -r "$scratch"' EXIT
bin=$(realpath "${VERIFY_BIN_DIR:-target/debug}")
benchmark=${VERIFY_BENCHMARK:-"$bin/examples/benchmark"}
grants=${VERIFY_GRANTS_FILE:-deploy/runtime-grants.sql}
assets=${VERIFY_ASSETS:-100}
results=${VERIFY_RESULTS_DIR:-"$scratch/results"}
mkdir -p "$results"
pg() { docker exec -i "$PG_CONTAINER" psql -U postgres -X -v ON_ERROR_STOP=1 dokslifernia_test "$@"; }
export DOKSLIFERNIA_BENCH_PASSWORD
DOKSLIFERNIA_BENCH_PASSWORD=$(openssl rand -hex 24)
export DOKSLIFERNIA_PORT=3000 DOKSLIFERNIA_ORIGIN=http://127.0.0.1:3000
export DOKSLIFERNIA_INTERNAL_URL="$DOKSLIFERNIA_ORIGIN"
if [[ "${VERIFY_RESOURCE_LIMITS:-0}" == 1 ]]; then
  scope=$(awk -F: '$1 == 0 {print $3}' /proc/self/cgroup)
  app_memory=$(cat "/sys/fs/cgroup$scope/memory.max")
  app_cpu=$(cat "/sys/fs/cgroup$scope/cpu.max")
  pg_memory=$(docker exec "$PG_CONTAINER" cat /sys/fs/cgroup/memory.max)
  pg_cpu=$(docker exec "$PG_CONTAINER" cat /sys/fs/cgroup/cpu.max)
  printf 'Application memory.max=%s cpu.max=%s\nPostgreSQL memory.max=%s cpu.max=%s\n' \
    "$app_memory" "$app_cpu" "$pg_memory" "$pg_cpu"
  [[ "$app_memory" == 8053063680 && "$app_cpu" == "300000 100000" ]]
  [[ "$pg_memory" == 536870912 && "$pg_cpu" == "100000 100000" ]]
fi
"$bin/dokslifernia-server" migrate
runtime_password=$(openssl rand -hex 24)
printf "CREATE ROLE runtime_smoke LOGIN PASSWORD '%s';\n" "$runtime_password" | pg
pg -v app_role=runtime_smoke < "$grants"
# Evaluate effective privileges, including grants inherited from PUBLIC.
[[ $(pg -At <<'SQL'
SELECT has_column_privilege('runtime_smoke','workers','last_seen_at','UPDATE')
   AND has_column_privilege('runtime_smoke','workers','revoked_at','UPDATE')
   AND NOT has_column_privilege('runtime_smoke','workers','token_hash','UPDATE')
   AND NOT has_column_privilege('runtime_smoke','workers','expires_at','UPDATE')
   AND NOT has_table_privilege('runtime_smoke','workers','INSERT')
   AND NOT has_table_privilege('runtime_smoke','accounts','UPDATE')
   AND NOT has_table_privilege('runtime_smoke','sources','DELETE')
   AND has_table_privilege('runtime_smoke','audit_events','INSERT')
   AND NOT has_table_privilege('runtime_smoke','audit_events','SELECT,UPDATE,DELETE,TRUNCATE')
   AND NOT has_schema_privilege('runtime_smoke','public','CREATE');
SQL
) == t ]]
printf '%s\n' "$DOKSLIFERNIA_BENCH_PASSWORD" |
  "$bin/dokslifernia-server" create-account benchmark operator 0
token=$("$bin/dokslifernia-server" create-worker | awk '/^Worker token / {print $3}')
runtime_url="postgres://runtime_smoke:$runtime_password@127.0.0.1:${POSTGRES_PORT:-5432}/dokslifernia_test"
DATABASE_URL="$runtime_url" env -u DOKSLIFERNIA_PARSER \
  "$bin/dokslifernia-server" >"$scratch/server.log" 2>&1 &
pids+=("$!")
curl --noproxy '*' --retry 10 --retry-connrefused --retry-delay 1 --max-time 20 -fsS "$DOKSLIFERNIA_ORIGIN/health"
curl --noproxy '*' --max-time 5 -fsS "$DOKSLIFERNIA_ORIGIN/ready"
DOKSLIFERNIA_WORKER_TOKEN="$token" env -u DATABASE_URL -u DOKSLIFERNIA_PARSER \
  "$bin/dokslifernia-worker" >"$scratch/worker.log" 2>&1 &
pids+=("$!")
"$benchmark" prepare "$scratch/fixtures" "$assets"
(cd "$scratch/fixtures" && sha256sum manifest.json queries.json) | tee "$results/dataset.sha256"
# The runtime credential can finish jobs. Maintenance commands require the
# separate collection-maintenance permission.
if denied=$(DATABASE_URL="$runtime_url" "$bin/dokslifernia-server" redrive-job \
    00000000-0000-0000-0000-000000000000 0 "$scratch/fixtures/images/0.png" 2>&1); then
  echo "runtime role unexpectedly passed the redrive authorization check" >&2
  exit 1
fi
[[ "$denied" == *"requires the collection maintenance database role"* ]]
if denied=$(DATABASE_URL="$runtime_url" "$bin/dokslifernia-server" refresh-perceptual \
    "$scratch/fixtures/manifest.json" 2>&1); then
  echo "runtime role unexpectedly passed the refresh authorization check" >&2
  exit 1
fi
[[ "$denied" == *"requires the collection maintenance database role"* ]]

"$bin/dokslifernia-server" import "$scratch/fixtures/manifest.json"
for i in {1..60}; do
  [[ $(pg -Atc "SELECT count(*) FROM jobs WHERE state='completed'") == "$assets" ]] && break
  sleep 1
done
DOKSLIFERNIA_PARSER="$bin/dokslifernia-parser" \
  "$benchmark" measure "$scratch/fixtures" "$assets" | tee "$results/search.json"
python3 scripts/benchmark-http.py "$scratch/fixtures" | tee "$results/http.json"
python3 scripts/verify-benchmarks.py "$results" "$assets"
if [[ "${VERIFY_RESOURCE_LIMITS:-0}" == 1 ]]; then
  printf '\nApplication scope peak memory (bytes)\n'
  cat "/sys/fs/cgroup$scope/memory.peak"
  printf '\nApplication scope CPU usage\n'
  cat "/sys/fs/cgroup$scope/cpu.stat"
  printf '\nPostgreSQL peak memory (bytes)\n'
  docker exec "$PG_CONTAINER" cat /sys/fs/cgroup/memory.peak
  printf '\nPostgreSQL CPU usage\n'
  docker exec "$PG_CONTAINER" cat /sys/fs/cgroup/cpu.stat
fi
if [[ "${VERIFY_BROWSER:-0}" == 1 ]]; then
  python3 scripts/browser-smoke.py "$scratch/fixtures/images/0.png"
fi
