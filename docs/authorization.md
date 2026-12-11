# Authentication and authorization

Operators and admins sign in using local accounts provisioned by maintenance.
The Argon2id password hash includes a random salt. The server checks a dummy
hash for an unknown valid username and bounds concurrent password hashing.
Session cookies contain a random opaque bearer value. PostgreSQL stores
only its digest along with a separate CSRF token. Cookies are host-only,
Secure, HttpOnly and SameSite Strict. Sessions expire after 30 idle minutes
or eight hours. Sign-in replaces the presented session, logout revokes the
current session, and `POST /api/session/rotate` rotates the cookie and CSRF
token without extending the original absolute lifetime. Disable-account
revokes the account's sessions.

Mutations require the configured same-origin header. Cookie-authenticated
mutations also require the session-bound CSRF token. HTML uploads submit it in
the first multipart field. API requests use `X-CSRF-Token`. Login uses the
strict origin check. In-memory rate limits are 24 login attempts and 60
investigations per minute per server. These are aggregate availability limits
that reset on restart. An HTTPS edge should additionally enforce per-client
limits. A limited database pool, one concurrent browser parser and hard
request deadlines cap expensive work.

Operators and admins can investigate images and create private cases. Admins
can revoke machines, with no private case bypass. Case access requires
clearance at least equal to the case sensitivity and either ownership or
explicit membership. A viewer can read. An editor can read and edit notes.
Only the owner can delete the case or change membership. Unavailable resource
responses hide case existence. Cases retain user-entered notes. Investigation
uploads and reports are ephemeral unless the user downloads them. No automatic
case attachment or report retention is implemented.

Machine identities use expiring bearer tokens and separate endpoint rules.
They cannot use human sessions or query case data. Maintenance access is
through separately authorized database credentials. PostgreSQL audit rows
record actor, action, resource ID where relevant, and timestamp. Audit rows
exclude passwords, tokens, image content, query digests and case notes.
