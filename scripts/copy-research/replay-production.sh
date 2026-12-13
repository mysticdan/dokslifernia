#!/usr/bin/env bash
# Reproduce the frozen NGA baseline with optimized production processes on loopback.
set -euo pipefail
umask 077
root=$(realpath "$1")
bin=$(realpath "$2")
results="$3"
mkdir "$results"
results=$(realpath "$results")
export DOKSLIFERNIA_BENCH_REVISION
DOKSLIFERNIA_BENCH_REVISION=$(git rev-parse HEAD)
export DOKSLIFERNIA_PORT="${DOKSLIFERNIA_PORT:-3000}"
export DOKSLIFERNIA_ORIGIN="http://127.0.0.1:$DOKSLIFERNIA_PORT"
export DOKSLIFERNIA_INTERNAL_URL="$DOKSLIFERNIA_ORIGIN"
export DOKSLIFERNIA_PARSER="$bin/dokslifernia-parser"
pg_image=postgres:16-bookworm@sha256:cd0e9518bda5f2ea667ff84d22795d089720c883f288e215d97ce57437e8ef37
password=$(openssl rand -hex 24)
runtime_password=$(openssl rand -hex 24)
export DOKSLIFERNIA_BENCH_PASSWORD
DOKSLIFERNIA_BENCH_PASSWORD=$(openssl rand -hex 24)
pids=()
pg_container=$(docker run --rm -d --memory 512m --cpus 1 -p 127.0.0.1::5432 \
  -e POSTGRES_PASSWORD="$password" -e POSTGRES_DB=dokslifernia_test "$pg_image")
cleanup() {
  for pid in "${pids[@]}"; do kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true; done
  docker stop -t 5 "$pg_container" >/dev/null
}
trap cleanup EXIT
pg() { docker exec -i "$pg_container" psql -U postgres -X -v ON_ERROR_STOP=1 dokslifernia_test "$@"; }
ready() { docker exec "$pg_container" pg_isready -h 127.0.0.1 -U postgres -d dokslifernia_test; }
for attempt in {1..30}; do if ready; then break; fi; sleep 1; done
ready
address=$(docker port "$pg_container" 5432/tcp)
export DATABASE_URL="postgresql://postgres:$password@$address/dokslifernia_test"
runtime_url="postgresql://copy_research:$runtime_password@$address/dokslifernia_test"
pg -Atc 'SHOW server_version' > "$results/postgres-version.txt"
docker exec "$pg_container" cat /sys/fs/cgroup/cpu.max /sys/fs/cgroup/memory.max > "$results/postgres-cgroup.txt"
"$bin/dokslifernia-server" migrate
printf "CREATE ROLE copy_research LOGIN PASSWORD '%s';\n" "$runtime_password" | pg
pg -v app_role=copy_research < deploy/runtime-grants.sql
for cohort in tuning validation; do
  printf '%s\n' "$DOKSLIFERNIA_BENCH_PASSWORD" |
    "$bin/dokslifernia-server" create-account "bench_$cohort" operator 0
done
DATABASE_URL="$runtime_url" "$bin/dokslifernia-server" > "$results/server.log" 2>&1 &
pids+=("$!")
curl --noproxy '*' --retry 10 --retry-connrefused --retry-delay 1 --max-time 20 -fsS "$DOKSLIFERNIA_ORIGIN/ready"
for worker in 1 2; do
  token=$("$bin/dokslifernia-server" create-worker | awk '/^Worker token / {print $3}')
  DOKSLIFERNIA_WORKER_TOKEN="$token" env -u DATABASE_URL \
    "$bin/dokslifernia-worker" > "$results/worker-$worker.log" 2>&1 &
  pids+=("$!")
done
"$bin/dokslifernia-server" import "$root/manifest.json"
completed() { pg -Atc "SELECT count(*) FROM jobs WHERE state='completed'"; }
for attempt in {1..60}; do [[ $(completed) == 1000 ]] && break; sleep 1; done
[[ $(completed) == 1000 ]]
pg -Atc 'SELECT pg_database_size(current_database())' > "$results/database-bytes.txt"
for cohort in tuning validation; do
  dir="$results/$cohort"
  mkdir "$dir"
  { time DATABASE_URL="$runtime_url" "$bin/examples/benchmark" measure-external "$root" "$cohort" \
    > "$dir/search.json"; } 2> "$dir/search-time.txt"
  { time DOKSLIFERNIA_BENCH_USER="bench_$cohort" python3 scripts/benchmark-http.py \
    "$root" --external "$cohort" > "$dir/http.json"; } 2> "$dir/http-time.txt"
  status=0
  python3 scripts/verify-benchmarks.py "$dir" 1000 --external "$root" --cohort "$cohort" \
    --revision "$DOKSLIFERNIA_BENCH_REVISION" > /dev/null || status=$?
  printf '%s\n' "$status" > "$dir/verifier-exit.txt"
  python3 -c 'import json, sys; assert json.load(open(sys.argv[1]))["status"] == "BLOCKED"' "$dir/acceptance.json"
  [[ "$status" == 1 ]]
  if [[ ${COPY_QUALITY_SQL:-0} == 1 ]]; then
    { time DATABASE_URL="$runtime_url" "$bin/examples/benchmark" measure-copy-quality "$root" "$cohort" \
      > "$dir/quality-search.json"; } 2> "$dir/quality-search-time.txt"
  fi
done
