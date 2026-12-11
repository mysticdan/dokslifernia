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
generation and attempts counter. The database clock defines expiration.
The bundled worker uses the initial 20-second lease. Parsing has a
three-second deadline, so the former five-second parser heartbeat could
not extend a normally scheduled attempt. Worker HTTP requests have
eight-second deadlines. A delayed claim or a completion retry can run
past expiry, in which case fencing protects the next assignment. The
authenticated renewal endpoint remains available and caps the claim at
two minutes. Authenticated worker requests still update last-contact time.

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

Delivery can repeat within the retry budget. A lost claim reply can consume
an attempt before a worker has parsed any bytes. Recovery needs an eligible
worker polling while attempts remain. Exhaustion is terminal and requires
administrative redrive. A single primary remains a single point of failure.
Database storage loss, unsafe PostgreSQL durability settings or operator deletion
can remove jobs. Source deletion deliberately removes its jobs.

A local process fault test terminated an actual worker while its assignment
was leased and kept PostgreSQL and the server running. A separately scoped
worker waited for lease expiry and completed generation 2. The database
recorded two attempts and one observation.

Failed jobs remain deduplication records. Import counts them separately and
leaves them terminal. A maintenance operator can query `jobs` for the job ID,
state, recorded digest and generation, then run
`dokslifernia-server redrive-job JOB_ID FAILED_GENERATION ORIGINAL_FILE`
using the maintenance database login, which can delete source records.
The serving role lacks this privilege. The CLI validates the image in the
sandbox and requires the original SHA-256 and an authorized source. Legacy
jobs without a recorded digest are ineligible. The original file must come
from trusted staging because terminal jobs discard payload bytes.

A successful redrive keeps the job ID, appends an audit event, increments
the fencing generation and resets the three-attempt budget. It shares the
enqueue capacity lock with import and source deletion. Repeating the same
command after a successful commit returns a generation conflict and leaves
the queue unchanged. Inspect the job to resolve a lost CLI response.

The [reliability matrix](reliability.md) defines the invariants at the
acknowledgment, lease and transaction boundaries. It records local
process crashes, delayed and discarded HTTP exchanges, PostgreSQL restart
on persistent storage and restore to an independent PostgreSQL instance.
