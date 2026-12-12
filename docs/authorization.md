# Authentication and authorization

Operators and admins sign in using local accounts provisioned by maintenance.
The Argon2id password hash includes a random salt. The server checks a dummy
hash for an unknown valid username and bounds concurrent password hashing.
Session cookies contain a random opaque bearer value. PostgreSQL stores
only its digest along with a separate CSRF token. Cookies are host-only,
Secure, HttpOnly and SameSite Strict. Sessions expire after 30 idle minutes
or eight hours. Sign-in revokes the presented active session family and
issues a new family. Logout revokes the current family, and
`POST /api/session/rotate` rotates the cookie and CSRF token within that
family while preserving the original absolute lifetime. Logout, rotation,
sign-in replacement and administrative account disable serialize on the
affected accounts. Rotation checks expiry and revocation after acquiring
the transaction lock. A request already
authorized before revocation can continue within its request deadline.

Mutations require the configured same-origin header. Cookie-authenticated
mutations also require the session-bound CSRF token. HTML uploads submit it in
the first multipart field. API requests require exactly one
`X-CSRF-Token`. Login uses the strict origin check. The process admits
up to 24 login attempts per
minute globally, six per submitted username and 18 per TCP peer IP.
Investigations have 60 global and 24 per-account admissions per minute.
The processing slot must be available before either budget is charged.
Per-key denials also leave the aggregate budget intact. Only admitted keys
occupy memory. These fixed windows reset on restart. Once the global budget
is exhausted, other usernames and peers also receive 429 until the window
resets. The service keys on the canonical socket peer and ignores forwarding
headers. A shared proxy has a shared login peer budget. Apply verified
client-IP limits at the HTTPS edge when distinct clients share a proxy.
The service admits one login verifier and one investigation at a time, with
immediate 429 responses when the corresponding slot is busy. Each investigation
has five seconds to read multipart data after session and request-header
checks. The HTML form's CSRF field shares that deadline. An incomplete
upload returns 408 and releases the investigation slot. The overall handler
deadline remains 15 seconds.

Operators and admins can investigate images and create private cases. Admins
can revoke machines, with no private case bypass. Case access requires
clearance at least equal to the case sensitivity and either ownership or
explicit membership. A viewer can read. An editor can read and edit notes.
Only the owner can delete the case or change membership. Unavailable resource
responses hide case existence. The list returns the 100 most recently updated
accessible cases. Each edit replaces the notes in one transaction, with the
last committed edit taking precedence. Cases retain user-entered notes. Investigation
uploads and reports are ephemeral unless the user downloads them. No automatic
case attachment or report retention is implemented.

Machine identities use expiring bearer tokens and separate endpoint rules.
They cannot use human sessions or query case data. Maintenance access is
through separately authorized database credentials. PostgreSQL audit rows
record actor, action, resource ID where relevant, and timestamp. Audit rows
exclude passwords, tokens, image content, query digests and case notes.

## Anonymous demo decision

The live investigation workflow requires a provisioned account, including
for read-only search. The requirement is a product choice for the MVP
because uploads consume a shared parser and may carry private evidence.
The account limit and session-bound CSRF protection also give the service
a way to handle abuse and revoke access.

A restricted public demo could show pre-generated reports over reviewed
public-domain fixtures, using static assets and no upload or database
access. That would demonstrate analysis and provenance while keeping the
administrative routes, workers and private cases behind existing controls.
An anonymous upload demo would require separately enforced admission,
an explicit dataset boundary, and operational abuse testing at the edge.
The current configuration keeps live investigation authenticated.
