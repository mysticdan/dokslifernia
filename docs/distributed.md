# Distributed indexing guarantees

The PostgreSQL primary is the source of truth. A successful collection submission
has committed the job and payload before acknowledgment. Each worker uses an
individually provisioned, expiring bearer credential. Its scope permits it to
claim one authorized asset at a time and to renew or finish its own generation.
The worker transport uses HTTPS outside numeric loopback. Workers require no
PostgreSQL account or connection string.

Claims use `FOR UPDATE SKIP LOCKED`. The credential row serializes claims
from a single machine identity. If the claim response is lost, another claim
with that identity returns its active assignment. A different identity can
take over after expiry and retry delay. Each claim increments the fencing
generation and attempts counter. The database clock defines expiration. The
worker renews every five seconds when analyzing. The lease lasts up to twenty
seconds and a claim may renew for up to two minutes in total.

Completion locks the assignment and serializes with source deletion, verifies the owner, generation,
lease and expected digest, and atomically commits asset, observation, audit and
job state. A repeated completion for the same accepted generation acknowledges
the previous result. It performs no index write. A new generation rejects
older completions. A worker is trusted to compute fingerprint and evidence for
its assigned bytes. Authentication and fencing do not prove computational
correctness against a compromised worker.

Transient failures retry with exponential delay and jitter. A third failure or
expiry is terminal. Pollers reap expired exhausted jobs. Graceful worker
shutdown drains the current assignment. If it is killed, the lease recovers the
assignment within the attempt budget. The importer limits work in progress to
256 jobs and 128 MiB of queued payload, under an enqueue transaction lock.

Execution is at least once within the retry budget. Reprocessing may occur after
a lost response, slow worker or crash. A single primary provides no high
availability. Database storage loss, unsafe PostgreSQL durability settings or
operator deletion can remove jobs. Source deletion deliberately removes its jobs.

A local process fault test terminated an actual worker while its assignment
was leased and kept PostgreSQL and the server running. A separately scoped
worker waited for lease expiry and completed generation 2. The database
recorded two attempts and one observation.
