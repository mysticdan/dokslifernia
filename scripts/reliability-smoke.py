#!/usr/bin/env python3
"""Run real-process queue fault tests with disposable PostgreSQL storage."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
import hashlib
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import queue
import runpy
import secrets
import select
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import uuid

ROOT = Path(__file__).resolve().parent.parent
IMAGE = (ROOT / "deploy/compose.dev.yaml").read_text().split("image: ", 1)[1].splitlines()[0]
CLAIM = "/internal/v1/claim"


def run(*args, **options):
    return subprocess.run(args, check=True, timeout=90, stdout=subprocess.PIPE, **options).stdout


def until(check, name, timeout=42):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if value := check():
            return value
        time.sleep(0.25)
    raise TimeoutError(name)


def request(port, path, token=None, body=b"", method="POST"):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        return response.status, {k.lower(): v for k, v in response.getheaders()}, response.read()
    finally:
        connection.close()


class Link(ThreadingHTTPServer):
    """Forward only to this lab's loopback coordinator, under a per-worker fault rule."""
    daemon_threads = True

    def __init__(self, upstream, rule):
        self.upstream = upstream
        self.rule = rule
        self.errors = queue.Queue()
        super().__init__(("127.0.0.1", 0), LinkHandler)
        self.thread = threading.Thread(target=self.serve_forever, daemon=True)
        self.thread.start()

    def close(self):
        self.shutdown()
        self.server_close()
        self.thread.join()
        if not self.errors.empty():
            raise self.errors.get()


class LinkHandler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
        token = self.headers["Authorization"].removeprefix("Bearer ")

        def forward():
            return request(self.server.upstream, self.path, token, body)

        try:
            response = self.server.rule(self.path, body, forward)
            if response is None:
                return
            status, headers, content = response
            self.send_response(status)
            for name in ("content-type", "x-job-id", "x-generation"):
                if name in headers:
                    self.send_header(name, headers[name])
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        except (BrokenPipeError, ConnectionResetError):
            # Expected when the worker times out while its response is delayed.
            pass
        except (ConnectionRefusedError, TimeoutError, http.client.RemoteDisconnected):
            # The upstream is deliberately unavailable in some scenarios.
            pass
        except Exception as error:
            self.server.errors.put(error)


class HoldFinish:
    def __init__(self, forward=True):
        self.forward = forward
        self.reached = queue.Queue()
        self.release = threading.Event()
        self.sent = queue.Queue()

    def __call__(self, path, body, send):
        if path == CLAIM:
            return send()
        self.reached.put((path, body))
        if self.release.wait(12) and self.forward:
            response = send()
            self.sent.put(response[0])
            return response
        return None


class Postgres:
    def __init__(self, stack):
        self.name = "dokslifernia-fault-" + uuid.uuid4().hex[:12]
        self.password = secrets.token_hex(20)
        self.runtime_password = secrets.token_hex(20)
        stack.callback(subprocess.run, ["docker", "volume", "rm", self.name],
                       stdout=subprocess.DEVNULL, check=False, timeout=20)
        run("docker", "volume", "create", self.name)
        stack.callback(subprocess.run, ["docker", "rm", "-f", self.name],
                       stdout=subprocess.DEVNULL, check=False, timeout=20)
        env = {**os.environ, "POSTGRES_PASSWORD": self.password, "POSTGRES_DB": "dokslifernia"}
        self.port = unused_port()
        run("docker", "run", "-d", "--name", self.name, "-p", f"127.0.0.1:{self.port}:5432",
            "-e", "POSTGRES_PASSWORD", "-e", "POSTGRES_DB", "--memory", "512m",
            "--cpus", "1", "-v", f"{self.name}:/var/lib/postgresql/data", IMAGE, env=env)
        self.ready()

    def ready(self):
        def accepting():
            result = subprocess.run(
                ["docker", "exec", self.name, "pg_isready", "-h", "127.0.0.1", "-U", "postgres"],
                capture_output=True, timeout=5,
            )
            return result.returncode == 0

        until(accepting, "PostgreSQL recovery")

    def url(self, role, password):
        return f"postgresql://{role}:{password}@127.0.0.1:{self.port}/dokslifernia"

    def sql(self, text):
        return run("docker", "exec", "-i", self.name, "psql", "-XAt", "-v", "ON_ERROR_STOP=1",
                   "-U", "postgres", "-d", "dokslifernia", input=text.encode()).decode().strip()

    def runtime(self):
        sql = (ROOT / "deploy/runtime-grants.sql").read_text()
        self.sql(f"CREATE ROLE runtime LOGIN PASSWORD '{self.runtime_password}';\n"
                 + sql.replace(':"app_role"', '"runtime"'))
        return self.url("runtime", self.runtime_password)

    def kill(self):
        run("docker", "kill", "--signal", "KILL", self.name)

    def start(self):
        run("docker", "start", self.name)
        self.ready()

    def dump(self):
        return run("docker", "exec", self.name, "pg_dump", "-U", "postgres", "-Fc", "dokslifernia")

    def restore(self, dump):
        run("docker", "exec", "-i", self.name, "pg_restore", "-U", "postgres",
            "--exit-on-error", "--no-owner", "--no-acl", "-d", "dokslifernia", input=dump)


def unused_port():
    with socket.socket() as reserve:
        reserve.bind(("127.0.0.1", 0))
        return reserve.getsockname()[1]


def stop(process, sig=signal.SIGKILL):
    if process.poll() is None:
        process.send_signal(sig)
    return process.wait(timeout=25)


def paused_parser(worker, executable):
    def status(process):
        return dict(line.split(":\t", 1) for line in (process / "status").read_text().splitlines()
                    if ":\t" in line)

    inherited = int(status(Path(f"/proc/{worker.pid}"))["Seccomp_filters"])
    deadline = time.monotonic() + 4
    while time.monotonic() < deadline:
        for process in Path("/proc").iterdir():
            if not process.name.isdecimal():
                continue
            try:
                fields = status(process)
                if (int(fields["PPid"]) != worker.pid or int(fields["Seccomp_filters"]) <= inherited
                        or (process / "exe").readlink() != executable):
                    continue
                fd = os.pidfd_open(int(process.name))
                try:
                    signal.pidfd_send_signal(fd, signal.SIGSTOP)
                    return fd
                except ProcessLookupError:
                    os.close(fd)
            except (FileNotFoundError, ProcessLookupError, PermissionError):
                continue
        time.sleep(0.002)
    raise TimeoutError("did not observe the worker's sandboxed parser")


def kill_parser(fd):
    try:
        signal.pidfd_send_signal(fd, signal.SIGKILL)
    except ProcessLookupError:
        pass


class Lab:
    def __init__(self, stack, work, binaries, pg, migrate=True, fixtures=None):
        self.stack = stack
        self.work = work
        self.bin = binaries
        self.pg = pg
        clean_env = {k: v for k, v in os.environ.items() if not k.startswith("DOKSLIFERNIA_")}
        self.env = {**clean_env, "DATABASE_URL": pg.url("postgres", pg.password),
                    "DOKSLIFERNIA_PARSER": str(binaries / "dokslifernia-parser")}
        self.port = unused_port()
        stem = f"http://127.0.0.1:{self.port}"
        self.env.update(DOKSLIFERNIA_ORIGIN=stem, DOKSLIFERNIA_PORT=str(self.port))
        self.fixtures = fixtures or work / "fixtures"
        self.counter = 0
        if migrate:
            self.cli("migrate")
            run(binaries / "examples/benchmark", "prepare", self.fixtures, "100")
        assert pg.sql("SHOW fsync;") == pg.sql("SHOW synchronous_commit;") == "on"
        self.runtime_url = pg.runtime()
        self.server = self.start_server()

    def spawn(self, stack, name, cmd, env):
        output = stack.enter_context(tempfile.NamedTemporaryFile(
            prefix=name + "-", dir=self.work, delete=False))
        process = subprocess.Popen(cmd, env=env, stdout=output, stderr=output)
        stack.callback(stop, process)
        return process

    def start_server(self):
        self.server = self.spawn(self.stack, "server", [self.bin / "dokslifernia-server"],
                                 {**self.env, "DATABASE_URL": self.runtime_url})

        def ready():
            if self.server.poll() is not None:
                raise RuntimeError(f"coordinator exited {self.server.returncode}")
            try:
                return request(self.port, "/ready", method="GET")[0] == 200
            except (ConnectionError, TimeoutError):
                return False

        until(ready, "coordinator readiness")
        return self.server

    def cli(self, *args, **options):
        return run(self.bin / "dokslifernia-server", *args, env=self.env, **options).decode()

    def worker(self, stack, rule=None, identity=None):
        if identity is None:
            values = self.cli("create-worker").splitlines()
            identity = (values[0].split()[-1], values[1].split()[-1])
        identity_id, token = identity
        port = self.port
        if rule:
            link = Link(port, rule)
            stack.callback(link.close)
            port = link.server_port
        env = {**self.env, "DOKSLIFERNIA_WORKER_TOKEN": token,
               "DOKSLIFERNIA_INTERNAL_URL": f"http://127.0.0.1:{port}"}
        del env["DATABASE_URL"]
        process = self.spawn(stack, "worker", [self.bin / "dokslifernia-worker"], env)
        return process, identity_id, token

    def manifest(self, count=1):
        entries = json.loads((self.fixtures / "manifest.json").read_text())["entries"]
        start = self.counter
        self.counter += count
        selected = entries[start:self.counter]
        assert len(selected) == count
        target = self.fixtures / f"fixture-{start}.json"
        target.write_text(json.dumps({"version": 1, "entries": selected}))
        return target, selected

    def submit(self):
        manifest, (entry,) = self.manifest()
        assert self.cli("import", manifest).startswith("1 jobs added")
        return manifest, entry

    def snapshot(self, entry):
        source = entry["source_id"]
        line = self.pg.sql(f"""
          SELECT row_to_json(q) FROM (
            SELECT j.id, j.state, j.attempts, j.generation, j.worker_id,
              octet_length(j.payload) AS payload_bytes,
              (SELECT count(*) FROM observations WHERE source_id=j.source_id) AS observations,
              (SELECT count(*) FROM audit_events WHERE action='job.completed'
                 AND resource_id=j.id::text) AS completions,
              (SELECT count(*) FROM audit_events WHERE action='job.claim'
                 AND resource_id=j.id::text) AS claims
            FROM jobs j WHERE j.source_id='{source}'
          ) q;
        """)
        return json.loads(line) if line else None

    def complete(self, entry, attempts=1, generation=1):
        def finished():
            job = self.snapshot(entry)
            return job if job and job["state"] == "completed" else None

        job = until(finished, "completion")
        assert (job["attempts"], job["generation"], job["observations"]) == (attempts, generation, 1), job
        assert job["payload_bytes"] == 0, job
        return job

    def replay(self, token, envelope):
        path, body = envelope
        return request(self.port, path, token, body)[0]


class Results:
    def __init__(self, path):
        self.path = path

    @contextmanager
    def scenario(self, name):
        start = time.monotonic()
        record = {"scenario": name, "passed": False}

        def mark():
            return round(time.monotonic() - start, 3)

        try:
            yield record, mark
            record["passed"] = True
        except Exception as error:
            record["error"] = type(error).__name__
            raise
        finally:
            record["elapsed_s"] = mark()
            line = json.dumps(record, sort_keys=True)
            with self.path.open("a") as output:
                output.write(line + "\n")
            print(line, flush=True)


def recovery_cases(lab, results):
    with results.scenario("worker_sigkill_with_sandboxed_parser") as (result, mark), ExitStack() as stack:
        manifest, (entry,) = lab.manifest()
        make_png = runpy.run_path(str(ROOT / "scripts/parser-resources.py"))["fixture"]
        payload = make_png(1920, 1080)
        entry["file"] = "images/parser-lifetime.png"
        entry["sha256"] = hashlib.sha256(payload).hexdigest()
        (lab.fixtures / entry["file"]).write_bytes(payload)
        manifest.write_text(json.dumps({"version": 1, "entries": [entry]}))
        assert lab.cli("import", manifest).startswith("1 jobs added")
        worker, owner, _ = lab.worker(stack)
        fd = paused_parser(worker, lab.bin / "dokslifernia-parser")
        stack.callback(os.close, fd)
        stack.callback(kill_parser, fd)
        assert lab.snapshot(entry)["worker_id"] == owner
        assert not select.select([fd], [], [], 0)[0], "parser exited before fault"
        result["fault_at_s"] = mark()
        assert stop(worker) == -signal.SIGKILL
        result["parser_exited"] = bool(select.select([fd], [], [], 2)[0])
        assert result["parser_exited"], "sandboxed parser survived worker death"
        _, replacement, _ = lab.worker(stack)
        result["job"] = lab.complete(entry, 2, 2)
        assert result["job"]["worker_id"] == replacement and result["job"]["completions"] == 1
        result["recovered_at_s"] = mark()

    with results.scenario("worker_sigkill_and_lease_reassignment") as (result, mark), ExitStack() as stack:
        _, entry = lab.submit()
        gate = HoldFinish(forward=False)
        worker, owner, token = lab.worker(stack, gate)
        envelope = gate.reached.get(timeout=15)
        assert lab.snapshot(entry)["worker_id"] == owner
        result["fault_at_s"] = mark()
        assert stop(worker) == -signal.SIGKILL
        _, replacement, outsider = lab.worker(stack)
        assert lab.replay(outsider, envelope) == 409
        result["foreign_finish"] = 409
        job = lab.complete(entry, 2, 2)
        assert job["worker_id"] == replacement and job["completions"] == 1
        result["recovered_at_s"] = mark()
        assert lab.replay(token, envelope) == 409
        result.update(job=job, stale_finish=409)
        gate.release.set()

    with results.scenario("coordinator_sigkill_during_processing") as (result, mark), ExitStack() as stack:
        _, entry = lab.submit()
        gate = HoldFinish()
        lab.worker(stack, gate)
        gate.reached.get(timeout=15)
        result["fault_at_s"] = mark()
        assert stop(lab.server) == -signal.SIGKILL
        lab.start_server()
        gate.release.set()
        assert gate.sent.get(timeout=10) == 204
        result["job"] = lab.complete(entry)
        result["recovered_at_s"] = mark()

    with results.scenario("coordinator_sigkill_inside_completion_transaction") as (result, mark), ExitStack() as stack:
        _, entry = lab.submit()
        gate = HoldFinish(forward=False)
        _, _, token = lab.worker(stack, gate)
        envelope = gate.reached.get(timeout=15)
        before = lab.snapshot(entry)
        assert before["state"] == "leased" and before["observations"] == before["completions"] == 0
        lab.pg.sql("""
          CREATE FUNCTION hold_completion() RETURNS trigger LANGUAGE plpgsql AS $$
          BEGIN
            IF NEW.action = 'job.completed' THEN
                PERFORM pg_advisory_xact_lock(2748,1);
            END IF;
            RETURN NEW;
          END $$;
          CREATE TRIGGER hold_completion BEFORE INSERT ON audit_events
            FOR EACH ROW EXECUTE FUNCTION hold_completion();
        """)
        locks = "SELECT count(*) FROM pg_locks WHERE locktype='advisory' AND classid=2748 AND objid=1"
        blocker = subprocess.Popen(
            ["docker", "exec", "-i", lab.pg.name, "psql", "-Xq", "-U", "postgres", "-d", "dokslifernia"],
            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
        )
        stack.callback(stop, blocker)
        blocker.stdin.write(b"SELECT pg_advisory_lock(2748,1);\n")
        blocker.stdin.flush()
        until(lambda: lab.pg.sql(locks + " AND granted") == "1", "transaction barrier")
        with ThreadPoolExecutor(max_workers=1) as executor:
            pending = executor.submit(lab.replay, token, envelope)
            until(lambda: lab.pg.sql(locks + " AND NOT granted") == "1",
                  "completion blocked before audit insert", timeout=5)
            assert lab.snapshot(entry) == before
            result["fault_at_s"] = mark()
            assert stop(lab.server) == -signal.SIGKILL
            try:
                pending.result(timeout=5)
            except (ConnectionResetError, http.client.RemoteDisconnected):
                result["connection_lost_before_commit"] = True
            else:
                raise AssertionError("completion reply arrived after coordinator kill")
        blocker.stdin.close()
        assert blocker.wait(timeout=5) == 0
        until(lambda: lab.pg.sql(locks) == "0", "completion transaction rollback", timeout=5)
        assert lab.snapshot(entry) == before
        digest = entry["sha256"]
        assert lab.pg.sql(f"SELECT count(*) FROM assets WHERE sha256='{digest}'") == "0"
        lab.pg.sql("DROP TRIGGER hold_completion ON audit_events; DROP FUNCTION hold_completion()")
        lab.start_server()
        assert lab.replay(token, envelope) == 204
        result["job"] = lab.complete(entry)
        assert result["job"]["completions"] == 1
        result["recovered_at_s"] = mark()
        gate.release.set()

    with results.scenario("postgres_sigkill_and_persistent_restart") as (result, mark), ExitStack() as stack:
        manifest, entry = lab.submit()
        job = lab.snapshot(entry)
        assert job["state"] == "pending" and job["payload_bytes"] > 0
        result["fault_at_s"] = mark()
        lab.pg.kill()
        assert request(lab.port, "/ready", method="GET")[0] == 503
        lab.pg.start()
        assert lab.snapshot(entry) == job
        assert lab.cli("import", manifest).startswith("0 jobs added")
        lab.worker(stack)
        result["job"] = lab.complete(entry)
        result["recovered_at_s"] = mark()

    with results.scenario("simultaneous_worker_coordinator_database_failure") as (result, mark), ExitStack() as stack:
        _, entry = lab.submit()
        gate = HoldFinish(forward=False)
        worker, _, _ = lab.worker(stack, gate)
        gate.reached.get(timeout=15)
        result["fault_at_s"] = mark()
        worker.kill()
        lab.server.kill()
        lab.pg.kill()
        assert worker.wait(timeout=10) == lab.server.wait(timeout=10) == -signal.SIGKILL
        lab.pg.start()
        lab.start_server()
        assert lab.snapshot(entry)["state"] == "leased"
        lab.worker(stack)
        result["job"] = lab.complete(entry, 2, 2)
        result["recovered_at_s"] = mark()
        gate.release.set()


def transport_cases(lab, results):
    for method in ("claim", "finish"):
        with results.scenario(f"lost_{method}_response_after_commit") as (result, mark), ExitStack() as stack:
            _, entry = lab.submit()
            replies = queue.Queue()
            dropped = threading.Event()

            def lose_one(path, body, send):
                reply = send()
                expected = 200 if method == "claim" else 204
                if (path == CLAIM) == (method == "claim") and reply[0] == expected:
                    replies.put((path, body, reply, mark()))
                    if not dropped.is_set():
                        dropped.set()
                        time.sleep(8.5)
                        return None
                return reply

            lab.worker(stack, lose_one)
            _, _, first, fault = replies.get(timeout=15)
            _, _, second, recovered = replies.get(timeout=18)
            if method == "claim":
                assert first[1]["x-job-id"] == second[1]["x-job-id"]
                assert first[1]["x-generation"] == second[1]["x-generation"] == "1"
            assert recovered - fault >= 7
            job = lab.complete(entry)
            assert (job["claims"], job["completions"]) == (1, 1)
            result.update(fault_at_s=fault, retry_at_s=recovered, recovered_at_s=mark(),
                          withheld_s=8.5, upstream_statuses=[first[0], second[0]], job=job)

    with results.scenario("slow_claim_and_completion_retry_past_expiry") as (result, mark), ExitStack() as stack:
        _, entry = lab.submit()
        observed = queue.Queue()
        owner_claimed = threading.Event()
        finishes = 0

        def slow_link(path, body, send):
            nonlocal finishes
            if path == CLAIM:
                if owner_claimed.is_set():
                    return None
                reply = send()
                if reply[0] == 200:
                    owner_claimed.set()
                    observed.put(("claim", mark(), reply[0]))
                    time.sleep(7)
                return reply
            finishes += 1
            if finishes == 1:
                observed.put(("lost_request", mark(), None))
                time.sleep(8.5)
                return None
            time.sleep(6)
            reply = send()
            observed.put(("delayed_retry", mark(), reply[0]))
            return reply

        lab.worker(stack, slow_link)
        result["events"] = [observed.get(timeout=15)]
        _, replacement, _ = lab.worker(stack)
        result["events"].extend([observed.get(timeout=12), observed.get(timeout=18)])
        assert result["events"][-1][0::2] == ("delayed_retry", 409), result
        lease_age = round(result["events"][-1][1] - result["events"][0][1], 3)
        assert lease_age > 20
        job = lab.complete(entry, 2, 2)
        assert job["worker_id"] == replacement
        result.update(fault_at_s=result["events"][0][1], recovered_at_s=mark(),
                      lease_age_at_rejected_finish_s=lease_age, job=job)

    with results.scenario("temporary_bidirectional_worker_partition") as (result, mark), ExitStack() as stack:
        _, entry = lab.submit()
        partitioned = threading.Event()
        dropped = queue.Queue()
        reconnected = threading.Event()

        def partition(path, body, send):
            if partitioned.is_set() and not reconnected.is_set():
                return None
            if path != CLAIM and not partitioned.is_set():
                partitioned.set()
                dropped.put(mark())
                return None
            return send()

        lab.worker(stack, partition)
        result["fault_at_s"] = dropped.get(timeout=15)
        time.sleep(4)
        assert lab.snapshot(entry)["state"] == "leased"
        reconnected.set()
        result["link_restored_at_s"] = mark()
        result["job"] = lab.complete(entry)
        result["recovered_at_s"] = mark()


def worker_cases(lab, results):
    with results.scenario("revoke_worker_during_assignment") as (result, mark), ExitStack() as stack:
        _, entry = lab.submit()
        gate = HoldFinish()
        _, owner, token = lab.worker(stack, gate)
        envelope = gate.reached.get(timeout=15)
        result["fault_at_s"] = mark()
        lab.cli("revoke-worker", owner)
        gate.release.set()
        assert gate.sent.get(timeout=10) == 401
        assert lab.replay(token, envelope) == 401
        _, replacement, _ = lab.worker(stack)
        job = lab.complete(entry, 2, 2)
        assert job["worker_id"] == replacement
        result.update(recovered_at_s=mark(), revoked_finish=401, job=job)

    with results.scenario("retry_exhaustion_and_administrative_redrive") as (result, mark), ExitStack() as stack:
        manifest, entry = lab.submit()
        attempts = {}

        def blackhole_finishes(path, body, send):
            if path == CLAIM:
                return send()
            attempts[path] = (path, body)
            time.sleep(8.5)
            return None

        worker, owner, token = lab.worker(stack, blackhole_finishes)
        until(lambda: len(attempts) > 0, "first suppressed finish")
        result["fault_at_s"] = mark()

        def failed():
            job = lab.snapshot(entry)
            return job if job and job["state"] == "failed" else None

        # Timed-out finish pairs can keep the sole poller busy past lease expiry.
        terminal = until(failed, "expired retry budget", timeout=125)
        assert (terminal["attempts"], terminal["generation"], terminal["observations"],
                terminal["payload_bytes"], terminal["claims"]) == (3, 3, 0, 0, 3)
        assert lab.cli("import", manifest).startswith("0 jobs added")
        stop(worker)
        job_id = terminal["id"]
        last = attempts[f"/internal/v1/jobs/{job_id}/3/finish"]
        result.update(exhausted_at_s=mark(), terminal=terminal)
        lab.cli("redrive-job", job_id, "3", lab.fixtures / entry["file"])
        queued = lab.snapshot(entry)
        assert queued["id"] == job_id
        assert (queued["state"], queued["generation"], queued["attempts"]) == ("pending", 4, 0)
        assert lab.replay(token, last) == 409
        lab.worker(stack, identity=(owner, token))
        final = lab.complete(entry, 1, 5)
        assert final["worker_id"] == owner and lab.replay(token, last) == 409
        audit = lab.pg.sql(f"SELECT action FROM audit_events WHERE resource_id='{job_id}' ORDER BY id;").splitlines()
        assert audit == ["job.submit"] + ["job.claim"] * 3 + [
            "job.lease_exhausted", "job.redrive", "job.claim", "job.completed"], audit
        result.update(recovered_at_s=mark(), job=final, audit=audit, stale_finish=409)

    with results.scenario("competing_independent_workers") as (result, mark), ExitStack() as stack:
        manifest, entries = lab.manifest(6)
        assert lab.cli("import", manifest).startswith("6 jobs added")
        gates = [HoldFinish(), HoldFinish()]
        owners = [lab.worker(stack, gate)[1] for gate in gates]
        first_claims = [gate.reached.get(timeout=15)[0] for gate in gates]
        assert first_claims[0] != first_claims[1]
        for gate in gates:
            gate.release.set()
        jobs = [lab.complete(entry) for entry in entries]
        assert {job["worker_id"] for job in jobs} == set(owners)
        assert all(job["claims"] == job["completions"] == 1 for job in jobs)
        result.update(recovered_at_s=mark(), jobs=jobs)

    with results.scenario("graceful_worker_and_coordinator_shutdown") as (result, mark), ExitStack() as stack:
        manifest, entries = lab.manifest(2)
        assert lab.cli("import", manifest).startswith("2 jobs added")
        gate = HoldFinish()
        worker, _, _ = lab.worker(stack, gate)
        envelope = gate.reached.get(timeout=15)
        job_id = envelope[0].split("/")[4]
        first, second = sorted(entries, key=lambda entry: lab.snapshot(entry)["id"] != job_id)
        assert lab.snapshot(first)["id"] == job_id
        result["fault_at_s"] = mark()
        worker.send_signal(signal.SIGTERM)
        time.sleep(0.25)
        assert worker.poll() is None
        gate.release.set()
        assert worker.wait(timeout=12) == 0
        first_job = lab.complete(first)
        assert lab.snapshot(second)["state"] == "pending"
        assert stop(lab.server, signal.SIGTERM) == 0
        lab.start_server()
        lab.worker(stack)
        second_job = lab.complete(second)
        result.update(recovered_at_s=mark(), jobs=[first_job, second_job])


def backup_case(lab, results):
    with results.scenario("logical_backup_and_restore_to_new_instance") as (result, mark), ExitStack() as stack:
        _, entry = lab.submit()
        pending = lab.snapshot(entry)
        assert pending["state"] == "pending" and pending["payload_bytes"] > 0
        before = lab.pg.sql("SELECT count(*) FROM observations;")
        audit_before = lab.pg.sql("SELECT count(*) FROM audit_events;")
        result["fault_at_s"] = mark()
        backup = lab.pg.dump()
        restored = Postgres(stack)
        restored.restore(backup)
        assert restored.sql("SELECT count(*) FROM audit_events;") == audit_before
        restored_lab = Lab(stack, lab.work, lab.bin, restored, migrate=False, fixtures=lab.fixtures)
        assert restored_lab.snapshot(entry) == pending
        assert restored.sql("SELECT count(*) FROM observations;") == before
        restored_lab.worker(stack)
        job = restored_lab.complete(entry)
        assert lab.snapshot(entry) == pending
        result.update(recovered_at_s=mark(), backup_bytes=len(backup),
                      restored_observations_before_processing=int(before), job=job)
        lab.cli("delete-source", entry["source_id"])


def active(lab):
    return tuple(map(int, lab.pg.sql("""
        SELECT count(*),coalesce(sum(octet_length(payload)),0)
        FROM jobs WHERE state IN ('pending','leased');
    """).split("|")))


def capacity_fixture(lab, rows, payload_sql):
    source = str(uuid.uuid4())
    lab.pg.sql(f"""
        INSERT INTO sources(id,label,source_url,license,authorized)
        VALUES('{source}','capacity fixture','https://example.invalid','CC0',true);
        INSERT INTO jobs(id,source_id,payload)
        SELECT gen_random_uuid(),'{source}',{payload_sql} FROM generate_series(1,{rows}) AS n;
    """)
    return source


def maintenance_cases(lab, results):
    with results.scenario("concurrent_maintenance_and_delayed_deleted_job_finish") as (result, mark):
        refresh_manifest, refresh_entry = lab.submit()
        with ExitStack() as stack:
            lab.worker(stack)
            refresh_job = lab.complete(refresh_entry)
        lab.pg.sql(f"UPDATE assets SET evidence=evidence-'low_information' WHERE sha256='{refresh_entry['sha256']}';")

        _, redrive_entry = lab.submit()
        redrive_id = lab.snapshot(redrive_entry)["id"]
        lab.pg.sql(f"UPDATE jobs SET state='failed',generation=3,attempts=3,payload='' WHERE id='{redrive_id}';")
        redrive_args = ("redrive-job", redrive_id, "3", lab.fixtures / redrive_entry["file"])
        delete_manifest, delete_entry = lab.submit()
        with ExitStack() as stack:
            lab.worker(stack)
            deleted_initial = lab.complete(delete_entry)
        lab.pg.sql(f"UPDATE assets SET evidence=evidence-'low_information' WHERE sha256='{delete_entry['sha256']}';")
        assert lab.cli("refresh-perceptual", delete_manifest).startswith("1 jobs added")
        with ExitStack() as stack:
            gate = HoldFinish(forward=False)
            worker, _, token = lab.worker(stack, gate)
            delayed = gate.reached.get(timeout=15)
            assert delayed[0].split("/")[4] == lab.snapshot(delete_entry)["id"]
            stop(worker)
            gate.release.set()

        source = capacity_fixture(lab, 255, "'x'::bytea")
        assert active(lab)[0] == 256
        import_manifest, (import_entry,) = lab.manifest()
        barrier = threading.Barrier(5)

        def maintain(*args):
            barrier.wait(timeout=10)
            try:
                return lab.cli(*args, stderr=subprocess.PIPE)
            except subprocess.CalledProcessError as error:
                if args[0] == "redrive-job" and b"queue is full" in error.stderr:
                    return None
                raise RuntimeError(error.stderr.decode(errors="replace")) from error

        with ThreadPoolExecutor(max_workers=4) as pool:
            imported = pool.submit(maintain, "import", import_manifest)
            refreshed = pool.submit(maintain, "refresh-perceptual", refresh_manifest)
            redriven = pool.submit(maintain, *redrive_args)
            deleted = pool.submit(maintain, "delete-source", delete_entry["source_id"])
            result["fault_at_s"] = mark()
            barrier.wait(timeout=10)
            try:
                assert isinstance(deleted.result(timeout=15), str)
                peak = until(lambda: state if (state := active(lab))[0] == 256 else None,
                             "contention fills the freed slot")
                assert sum(bool(job and job["state"] == "pending") for job in [
                    lab.snapshot(import_entry), lab.snapshot(refresh_entry), lab.snapshot(redrive_entry),
                ]) == 1
                assert lab.replay(token, delayed) == 409
                assert lab.snapshot(delete_entry) is None
                assert lab.pg.sql(f"SELECT count(*) FROM observations WHERE source_id='{delete_entry['source_id']}';") == "0"
                assert lab.pg.sql(f"SELECT count(*) FROM assets WHERE sha256='{delete_entry['sha256']}';") == "0"
                result.update(at_capacity_jobs=peak[0], at_capacity_payload_bytes=peak[1], delayed_finish=409,
                              deleted_job={"state": "deleted", "observations": 0},
                              deleted_job_before_refresh=deleted_initial)
            finally:
                lab.cli("delete-source", source)
            assert imported.result(timeout=15).startswith("1 jobs added")
            assert refreshed.result(timeout=15).startswith("1 jobs added")
            redrive_result = redriven.result(timeout=15)
        if redrive_result is None:
            lab.cli(*redrive_args)
        assert active(lab)[0] == 3
        with ExitStack() as stack:
            lab.worker(stack)
            fresh = lab.complete(import_entry)
            refreshed_job = lab.complete(refresh_entry, 1, 3)
            redriven_job = lab.complete(redrive_entry, 1, 5)
        assert refreshed_job["id"] == refresh_job["id"]
        result.update(recovered_at_s=mark(), jobs=[fresh, refreshed_job, redriven_job])

    with results.scenario("byte_capacity_backpressure") as (result, mark):
        source = capacity_fixture(lab, 13, "decode(repeat('ab', CASE WHEN n=13 THEN 8388608 ELSE 10485760 END),'hex')")
        manifest, (entry,) = lab.manifest()
        assert active(lab) == (13, 128 * 1024 * 1024)
        with ThreadPoolExecutor(max_workers=1) as pool:
            result["fault_at_s"] = mark()
            rejected = pool.submit(lab.cli, "import", manifest)
            try:
                time.sleep(1)
                assert not rejected.done()
                assert lab.snapshot(entry) is None
                count, byte_count = active(lab)
                assert (count, byte_count) == (13, 128 * 1024 * 1024)
                result.update(at_capacity_jobs=count, at_capacity_payload_bytes=byte_count)
            finally:
                lab.cli("delete-source", source)
            assert rejected.result(timeout=15).startswith("1 jobs added")
        result.update(recovered_at_s=mark(), job=lab.snapshot(entry))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path, help="new JSON Lines results file")
    parser.add_argument("--bin", type=Path, default=ROOT / "target/debug", help="directory with built binaries")
    args = parser.parse_args()
    if not __debug__:
        parser.error("assertions must be enabled")
    args.results.parent.mkdir(parents=True, exist_ok=True)
    args.results.touch(exist_ok=False)
    results = Results(args.results)
    with ExitStack() as stack:
        work = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="dokslifernia-fault-")))
        try:
            pg = Postgres(stack)
            lab = Lab(stack, work, args.bin.resolve(), pg)
            recovery_cases(lab, results)
            transport_cases(lab, results)
            worker_cases(lab, results)
            backup_case(lab, results)
            maintenance_cases(lab, results)
        except Exception:
            for pattern in ("server-*", "worker-*"):
                logs = sorted(work.glob(pattern), key=lambda path: path.stat().st_mtime, reverse=True)
                for log in logs[:2]:
                    with log.open("rb") as tail:
                        tail.seek(max(0, log.stat().st_size - 2000))
                        print(tail.read().decode(errors="replace"), file=sys.stderr)
            raise


if __name__ == "__main__":
    main()
