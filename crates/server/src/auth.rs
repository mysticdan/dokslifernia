use crate::{jobs, web, ApiError, App};
use anyhow::{ensure, Context, Result};
use argon2::{
    password_hash::{PasswordHash, PasswordHasher, PasswordVerifier, SaltString},
    Argon2,
};
use axum::{
    extract::{ConnectInfo, DefaultBodyLimit, FromRequestParts, Path, State},
    http::{header, request::Parts, HeaderMap, HeaderValue, StatusCode},
    response::{IntoResponse, Redirect, Response},
    routing::post,
    Extension, Form, Router,
};
use dokslifernia_core::sha256;
use serde::Deserialize;
use sqlx::{PgPool, Postgres, Transaction};
use std::{
    collections::HashMap,
    hash::Hash,
    io::{self, BufRead, Read},
    net::{IpAddr, SocketAddr},
    sync::{Arc, Mutex},
    time::{Duration, Instant},
};
use subtle::ConstantTimeEq;
use tokio::sync::{OwnedSemaphorePermit, Semaphore, SemaphorePermit};
use uuid::Uuid;

const COOKIE: &str = "__Host-dokslifernia";
const UNAUTHORIZED: ApiError = (StatusCode::UNAUTHORIZED, "sign in required");
const FORBIDDEN: ApiError = (StatusCode::FORBIDDEN, "operation forbidden");
const BUSY: ApiError = (StatusCode::TOO_MANY_REQUESTS, "try again later");
const INTERNAL: ApiError = (
    StatusCode::SERVICE_UNAVAILABLE,
    "authentication unavailable",
);

pub struct Security {
    origin: String,
    dummy_hash: String,
    login_rate: RateLimit<String>,
    query_rate: RateLimit<Uuid>,
    login_slot: Arc<Semaphore>,
    query_slot: Semaphore,
}

struct RateLimit<K> {
    state: Mutex<RateWindow<K>>,
    global_max: u32,
    key_max: u32,
}

struct RateWindow<K> {
    start: Instant,
    total: u32,
    principals: HashMap<K, u32>,
    peers: HashMap<IpAddr, u32>,
}

impl<K: Eq + Hash> RateLimit<K> {
    fn new(global_max: u32, key_max: u32) -> Self {
        Self {
            state: Mutex::new(RateWindow {
                start: Instant::now(),
                total: 0,
                principals: HashMap::new(),
                peers: HashMap::new(),
            }),
            global_max,
            key_max,
        }
    }

    fn take(&self, key: K, peer: Option<(IpAddr, u32)>) -> Result<(), ApiError> {
        let mut state = self.state.lock().map_err(|_| INTERNAL)?;
        if state.start.elapsed() >= Duration::from_secs(60) {
            state.start = Instant::now();
            state.total = 0;
            state.principals.clear();
            state.peers.clear();
        }
        if state.total >= self.global_max
            || state.principals.get(&key).copied().unwrap_or_default() >= self.key_max
            || peer
                .is_some_and(|(ip, max)| state.peers.get(&ip).copied().unwrap_or_default() >= max)
        {
            return Err(BUSY);
        }
        // Only admitted requests can allocate a key or consume the global budget.
        state.total += 1;
        *state.principals.entry(key).or_default() += 1;
        if let Some((ip, _)) = peer {
            *state.peers.entry(ip).or_default() += 1;
        }
        Ok(())
    }
}

impl Security {
    pub fn new(origin: String) -> Result<Self> {
        let parsed = url::Url::parse(&origin)?;
        ensure!(
            parsed.origin().ascii_serialization() == origin
                && (parsed.scheme() == "https"
                    || (parsed.scheme() == "http"
                        && matches!(parsed.host_str(), Some("127.0.0.1" | "[::1]")))),
            "DOKSLIFERNIA_ORIGIN must be an HTTPS origin or numeric loopback origin"
        );
        Ok(Self {
            origin,
            dummy_hash: hash_password(&token()?)?,
            login_rate: RateLimit::new(24, 6),
            query_rate: RateLimit::new(60, 24),
            login_slot: Arc::new(Semaphore::new(1)),
            query_slot: Semaphore::new(1),
        })
    }

    pub fn origin(&self, headers: &HeaderMap) -> Result<(), ApiError> {
        let mut origins = headers.get_all(header::ORIGIN).iter();
        if origins
            .next()
            .is_some_and(|value| value == self.origin.as_str())
            && origins.next().is_none()
        {
            Ok(())
        } else {
            Err(FORBIDDEN)
        }
    }

    fn admit_login(
        &self,
        username: String,
        peer: Option<IpAddr>,
    ) -> Result<OwnedSemaphorePermit, ApiError> {
        let slot = self
            .login_slot
            .clone()
            .try_acquire_owned()
            .map_err(|_| BUSY)?;
        self.login_rate
            .take(username, peer.map(|ip| (ip.to_canonical(), 18)))?;
        Ok(slot)
    }

    pub fn admit_query(&self, account: Uuid) -> Result<SemaphorePermit<'_>, ApiError> {
        let slot = self
            .query_slot
            .try_acquire()
            .map_err(|_| (StatusCode::TOO_MANY_REQUESTS, "analysis busy"))?;
        self.query_rate.take(account, None)?;
        Ok(slot)
    }
}

#[derive(Clone, Copy, PartialEq, Eq, Debug, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum Role {
    Operator,
    Admin,
}

impl Role {
    fn parse(role: &str) -> Option<Self> {
        match role {
            "operator" => Some(Self::Operator),
            "admin" => Some(Self::Admin),
            _ => None,
        }
    }
}

pub struct Session {
    pub account: Uuid,
    pub role: Role,
    pub clearance: i16,
    pub csrf: String,
    token_hash: String,
    family: Uuid,
}

struct SessionFamily {
    account: Uuid,
    id: Uuid,
}

impl Session {
    pub fn csrf(&self, supplied: Option<&str>) -> Result<(), ApiError> {
        if supplied.is_some_and(|value| self.csrf.as_bytes().ct_eq(value.as_bytes()).into()) {
            Ok(())
        } else {
            Err(FORBIDDEN)
        }
    }

    pub fn admin(&self) -> Result<(), ApiError> {
        if self.role == Role::Admin {
            Ok(())
        } else {
            Err(FORBIDDEN)
        }
    }
}

impl FromRequestParts<App> for Session {
    type Rejection = ApiError;

    async fn from_request_parts(parts: &mut Parts, state: &App) -> Result<Self, Self::Rejection> {
        session(&state.db, &parts.headers)
            .await?
            .ok_or(UNAUTHORIZED)
    }
}

pub async fn session(db: &PgPool, headers: &HeaderMap) -> Result<Option<Session>, ApiError> {
    let Some(token) = cookie(headers) else {
        return Ok(None);
    };
    let token_hash = sha256(token.as_bytes());
    let row: Option<(Uuid, String, i16, String, Uuid)> = sqlx::query_as(
        "UPDATE sessions s SET idle_until=LEAST(s.expires_at,clock_timestamp()+interval '30 minutes')
         FROM accounts a WHERE s.token_hash=$1 AND a.id=s.account_id AND a.disabled_at IS NULL
           AND s.revoked_at IS NULL AND s.expires_at>clock_timestamp() AND s.idle_until>clock_timestamp()
         RETURNING a.id,a.role,a.clearance,s.csrf_token,s.family_id",
    ).bind(&token_hash).fetch_optional(db).await.map_err(db_error)?;
    Ok(row.and_then(|(account, role, clearance, csrf, family)| {
        Some(Session {
            account,
            role: Role::parse(&role)?,
            clearance,
            csrf,
            token_hash,
            family,
        })
    }))
}

fn cookie(headers: &HeaderMap) -> Option<&str> {
    if headers
        .get_all(header::COOKIE)
        .iter()
        .any(|value| value.to_str().is_err())
    {
        return None;
    }
    let mut values = headers
        .get_all(header::COOKIE)
        .iter()
        .filter_map(|value| value.to_str().ok())
        .flat_map(|value| value.split(';'))
        .filter_map(|field| field.trim().split_once('='))
        .filter_map(|(name, value)| (name == COOKIE).then_some(value));
    let value = values.next()?;
    (values.next().is_none() && value.len() == 64 && value.bytes().all(|c| c.is_ascii_hexdigit()))
        .then_some(value)
}

fn db_error(error: sqlx::Error) -> ApiError {
    tracing::warn!(error = %error, "authentication database operation failed");
    INTERNAL
}

fn token() -> Result<String> {
    let mut bytes = [0u8; 32];
    getrandom::fill(&mut bytes)
        .map_err(|error| anyhow::anyhow!("random source unavailable: {error}"))?;
    Ok(hex::encode(bytes))
}

fn hash_password(password: &str) -> Result<String> {
    let random = token()?;
    let salt = SaltString::encode_b64(
        random
            .as_bytes()
            .get(..32)
            .context("salt generation failed")?,
    )
    .map_err(|_| anyhow::anyhow!("invalid generated salt"))?;
    Argon2::default()
        .hash_password(password.as_bytes(), &salt)
        .map(|hash| hash.to_string())
        .map_err(|_| anyhow::anyhow!("password hashing failed"))
}

fn valid_username(username: &str) -> bool {
    (3..=64).contains(&username.len())
        && username
            .bytes()
            .next()
            .is_some_and(|b| b.is_ascii_lowercase() || b.is_ascii_digit())
        && username
            .bytes()
            .all(|b| b.is_ascii_lowercase() || b.is_ascii_digit() || b"_.-".contains(&b))
}

pub async fn create_account(db: &PgPool, username: &str, role: &str, clearance: i16) -> Result<()> {
    ensure!(
        valid_username(username) && Role::parse(role).is_some() && matches!(clearance, 0 | 1),
        "invalid username, role or clearance"
    );
    let mut password = String::new();
    io::stdin().lock().take(1026).read_line(&mut password)?;
    let password = password.trim_end_matches(['\r', '\n']);
    ensure!(
        (12..=1024).contains(&password.len()),
        "password must contain 12 to 1024 UTF-8 bytes"
    );
    let id = Uuid::new_v4();
    let mut tx = db.begin().await?;
    sqlx::query(
        "INSERT INTO accounts(id,username,password_hash,role,clearance) VALUES($1,$2,$3,$4,$5)",
    )
    .bind(id)
    .bind(username)
    .bind(hash_password(password)?)
    .bind(role)
    .bind(clearance)
    .execute(&mut *tx)
    .await?;
    audit(&mut tx, "local-maintenance", "account.create", Some(id)).await?;
    tx.commit().await?;
    println!("Account ID {id}");
    Ok(())
}

pub async fn revoke_account(db: &PgPool, id: Uuid) -> Result<()> {
    let mut tx = db.begin().await?;
    lock_account_sessions(&mut tx, id).await?;
    sqlx::query(
        "UPDATE accounts SET disabled_at=clock_timestamp() WHERE id=$1 AND disabled_at IS NULL",
    )
    .bind(id)
    .execute(&mut *tx)
    .await?;
    sqlx::query("UPDATE sessions SET revoked_at=clock_timestamp() WHERE account_id=$1 AND revoked_at IS NULL")
        .bind(id).execute(&mut *tx).await?;
    audit(&mut tx, "local-maintenance", "account.disable", Some(id)).await?;
    tx.commit().await?;
    Ok(())
}

pub async fn audit(
    tx: &mut Transaction<'_, Postgres>,
    actor: &str,
    action: &str,
    resource: Option<Uuid>,
) -> Result<(), sqlx::Error> {
    sqlx::query("INSERT INTO audit_events(actor,action,resource_id) VALUES($1,$2,$3)")
        .bind(actor)
        .bind(action)
        .bind(resource.map(|id| id.to_string()))
        .execute(&mut **tx)
        .await?;
    Ok(())
}

#[derive(Deserialize)]
struct Credentials {
    username: String,
    password: String,
}

pub fn routes() -> Router<App> {
    Router::new()
        .route("/login", post(login))
        .route("/logout", post(logout))
        .route("/api/session/rotate", post(rotate))
        .route("/api/admin/workers/{id}/revoke", post(revoke_worker))
        .layer(DefaultBodyLimit::max(8192))
}

async fn login(
    State(app): State<App>,
    peer: Option<Extension<ConnectInfo<SocketAddr>>>,
    headers: HeaderMap,
    Form(input): Form<Credentials>,
) -> Result<Response, ApiError> {
    app.security.origin(&headers)?;

    if !valid_username(&input.username) || input.password.is_empty() || input.password.len() > 1024
    {
        return Err(UNAUTHORIZED);
    }
    let slot = app.security.admit_login(
        input.username.clone(),
        peer.map(|Extension(ConnectInfo(address))| address.ip()),
    )?;
    let previous = presented_family(&app.db, &headers).await?;
    let account: Option<(Uuid, String)> = sqlx::query_as(
        "SELECT id,password_hash FROM accounts WHERE username=$1 AND disabled_at IS NULL",
    )
    .bind(&input.username)
    .fetch_optional(&app.db)
    .await
    .map_err(db_error)?;
    let (account, hash) = account.map_or_else(
        || (None, app.security.dummy_hash.clone()),
        |(id, hash)| (Some(id), hash),
    );
    let verified = tokio::task::spawn_blocking(move || {
        let _slot = slot;
        PasswordHash::new(&hash).is_ok_and(|hash| {
            Argon2::default()
                .verify_password(input.password.as_bytes(), &hash)
                .is_ok()
        })
    })
    .await
    .map_err(|_| INTERNAL)?;
    let authenticated = account.filter(|_| verified);
    if authenticated.is_some() {
        sqlx::query(
            "DELETE FROM sessions WHERE token_hash IN (
            SELECT token_hash FROM sessions WHERE expires_at<=clock_timestamp()
            ORDER BY expires_at LIMIT 64 FOR UPDATE SKIP LOCKED
        )",
        )
        .execute(&app.db)
        .await
        .map_err(db_error)?;
    }
    let mut tx = app.db.begin().await.map_err(db_error)?;
    if let Some(id) = authenticated {
        let token = replace_session(&mut tx, id, previous).await?;
        audit(&mut tx, &id.to_string(), "session.login", None)
            .await
            .map_err(db_error)?;
        tx.commit().await.map_err(db_error)?;
        Ok(response_with_cookie(
            Redirect::to("/").into_response(),
            token.as_str(),
        ))
    } else {
        audit(&mut tx, "anonymous", "session.denied", None)
            .await
            .map_err(db_error)?;
        tx.commit().await.map_err(db_error)?;
        Ok((
            StatusCode::UNAUTHORIZED,
            web::login(Some("Sign-in failed."))?,
        )
            .into_response())
    }
}

async fn presented_family(
    db: &PgPool,
    headers: &HeaderMap,
) -> Result<Option<SessionFamily>, ApiError> {
    let Some(token) = cookie(headers) else {
        return Ok(None);
    };
    let previous: Option<(Uuid, Uuid)> = sqlx::query_as(
        "SELECT s.account_id,s.family_id FROM sessions s JOIN accounts a ON a.id=s.account_id
         WHERE s.token_hash=$1 AND s.revoked_at IS NULL AND a.disabled_at IS NULL
           AND s.expires_at>clock_timestamp() AND s.idle_until>clock_timestamp()",
    )
    .bind(sha256(token.as_bytes()))
    .fetch_optional(db)
    .await
    .map_err(db_error)?;
    Ok(previous.map(|(account, id)| SessionFamily { account, id }))
}

async fn replace_session(
    tx: &mut Transaction<'_, Postgres>,
    account: Uuid,
    previous: Option<SessionFamily>,
) -> Result<String, ApiError> {
    if let Some(previous) = previous {
        // Opposing account switches must acquire both advisory keys in the same order.
        sqlx::query(
            "SELECT pg_advisory_xact_lock(2747,key) FROM (
                SELECT DISTINCT hashtext(id::text) AS key FROM unnest($1::uuid[]) AS ids(id)
                ORDER BY key
             ) AS ordered",
        )
        .bind([account, previous.account])
        .execute(&mut **tx)
        .await
        .map_err(db_error)?;
        revoke_family(tx, previous.account, previous.id)
            .await
            .map_err(db_error)?;
    } else {
        lock_account_sessions(tx, account).await.map_err(db_error)?;
    }
    issue(tx, account, None).await
}

async fn issue(
    tx: &mut Transaction<'_, Postgres>,
    account: Uuid,
    previous: Option<&str>,
) -> Result<String, ApiError> {
    let token = token().map_err(|_| INTERNAL)?;
    let csrf = self::token().map_err(|_| INTERNAL)?;
    let result = sqlx::query(
        "INSERT INTO sessions(token_hash,account_id,csrf_token,expires_at,idle_until,family_id)
         SELECT $1,a.id,$3,COALESCE(s.expires_at,clock_timestamp()+interval '8 hours'),
           LEAST(COALESCE(s.expires_at,clock_timestamp()+interval '8 hours'),clock_timestamp()+interval '30 minutes'),
           COALESCE(s.family_id,gen_random_uuid())
         FROM accounts a LEFT JOIN sessions s ON s.account_id=a.id AND s.token_hash=$4
         WHERE a.id=$2 AND a.disabled_at IS NULL AND ($4::text IS NULL OR s.token_hash IS NOT NULL)",
    ).bind(sha256(token.as_bytes())).bind(account).bind(csrf).bind(previous)
        .execute(&mut **tx).await.map_err(db_error)?;
    if result.rows_affected() != 1 {
        return Err(UNAUTHORIZED);
    }
    Ok(token)
}

async fn lock_account_sessions(
    tx: &mut Transaction<'_, Postgres>,
    account: Uuid,
) -> Result<(), sqlx::Error> {
    sqlx::query("SELECT pg_advisory_xact_lock(2747,hashtext($1))")
        .bind(account.to_string())
        .execute(&mut **tx)
        .await?;
    Ok(())
}

async fn revoke_family(
    tx: &mut Transaction<'_, Postgres>,
    account: Uuid,
    family: Uuid,
) -> Result<(), sqlx::Error> {
    sqlx::query(
        "UPDATE sessions SET revoked_at=clock_timestamp()
         WHERE account_id=$1 AND family_id=$2 AND revoked_at IS NULL",
    )
    .bind(account)
    .bind(family)
    .execute(&mut **tx)
    .await?;
    Ok(())
}

fn response_with_cookie(mut response: Response, token: &str) -> Response {
    let age = if token.is_empty() { 0 } else { 28800 };
    if let Ok(value) = HeaderValue::from_str(&format!(
        "{COOKIE}={token}; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age={age}"
    )) {
        response.headers_mut().insert(header::SET_COOKIE, value);
    }
    response
}

#[derive(Deserialize)]
struct Logout {
    csrf: String,
}

async fn logout(
    State(app): State<App>,
    session: Session,
    headers: HeaderMap,
    Form(input): Form<Logout>,
) -> Result<Response, ApiError> {
    app.security.origin(&headers)?;
    session.csrf(Some(&input.csrf))?;
    let mut tx = app.db.begin().await.map_err(db_error)?;
    lock_account_sessions(&mut tx, session.account)
        .await
        .map_err(db_error)?;
    revoke_family(&mut tx, session.account, session.family)
        .await
        .map_err(db_error)?;
    audit(
        &mut tx,
        &session.account.to_string(),
        "session.logout",
        None,
    )
    .await
    .map_err(db_error)?;
    tx.commit().await.map_err(db_error)?;
    Ok(response_with_cookie(Redirect::to("/").into_response(), ""))
}

pub fn header_csrf(headers: &HeaderMap) -> Option<&str> {
    let mut values = headers.get_all("x-csrf-token").iter();
    let csrf = values.next()?.to_str().ok()?;
    values.next().is_none().then_some(csrf)
}

async fn rotate(
    State(app): State<App>,
    session: Session,
    headers: HeaderMap,
) -> Result<Response, ApiError> {
    app.security.origin(&headers)?;
    session.csrf(header_csrf(&headers))?;
    let mut tx = app.db.begin().await.map_err(db_error)?;
    let replacement = rotate_locked(&mut tx, &session).await?;
    audit(
        &mut tx,
        &session.account.to_string(),
        "session.rotate",
        None,
    )
    .await
    .map_err(db_error)?;
    tx.commit().await.map_err(db_error)?;
    Ok(response_with_cookie(
        StatusCode::NO_CONTENT.into_response(),
        &replacement,
    ))
}

async fn rotate_locked(
    tx: &mut Transaction<'_, Postgres>,
    session: &Session,
) -> Result<String, ApiError> {
    lock_account_sessions(tx, session.account)
        .await
        .map_err(db_error)?;
    let revoked = sqlx::query(
        "UPDATE sessions s SET revoked_at=clock_timestamp()
         FROM accounts a WHERE s.account_id=$2 AND a.id=s.account_id AND a.disabled_at IS NULL
           AND s.token_hash=$1 AND s.revoked_at IS NULL AND s.idle_until>clock_timestamp()
           AND s.expires_at>clock_timestamp()",
    )
    .bind(&session.token_hash)
    .bind(session.account)
    .execute(&mut **tx)
    .await
    .map_err(db_error)?;
    if revoked.rows_affected() != 1 {
        return Err(UNAUTHORIZED);
    }
    issue(tx, session.account, Some(&session.token_hash)).await
}

async fn revoke_worker(
    State(app): State<App>,
    session: Session,
    Path(id): Path<Uuid>,
    headers: HeaderMap,
) -> Result<StatusCode, ApiError> {
    app.security.origin(&headers)?;
    session.csrf(header_csrf(&headers))?;
    session.admin()?;
    jobs::revoke_as(&app.db, id, &session.account.to_string())
        .await
        .map_err(|error| {
            tracing::warn!(%error, "worker revocation failed");
            INTERNAL
        })?;
    Ok(StatusCode::NO_CONTENT)
}

#[cfg(test)]
mod tests {
    use super::*;
    use axum::{body::Body, http::Request};
    use dokslifernia_core::sandbox::Parser;
    use tower::ServiceExt;

    const ORIGIN: &str = "http://127.0.0.1:3000";

    fn app(db: PgPool) -> Result<App> {
        Ok(App {
            db,
            parser: Parser::without_anchors(std::path::Path::new("/unavailable")),
            security: Arc::new(Security::new(ORIGIN.into())?),
        })
    }

    #[test]
    fn full_processing_slots_do_not_spend_rate_budget() -> Result<()> {
        let security = Security::new(ORIGIN.into())?;
        let account = Uuid::new_v4();
        let peer = Some("127.0.0.1".parse()?);
        let login = security.admit_login("alice".into(), peer).unwrap();
        let query = security.admit_query(account).unwrap();

        for _ in 0..60 {
            assert!(security.admit_login("alice".into(), peer).is_err());
            assert!(security.admit_query(account).is_err());
        }
        assert_eq!(security.login_rate.state.lock().unwrap().total, 1);
        assert_eq!(security.query_rate.state.lock().unwrap().total, 1);
        drop((login, query));

        for _ in 1..6 {
            drop(security.admit_login("alice".into(), peer).unwrap());
        }
        assert!(security.admit_login("alice".into(), peer).is_err());
        assert!(security.admit_login("bob".into(), peer).is_ok());
        for _ in 1..24 {
            drop(security.admit_query(account).unwrap());
        }
        assert!(security.admit_query(account).is_err());
        assert!(security.admit_query(Uuid::new_v4()).is_ok());
        Ok(())
    }

    #[test]
    fn rate_limits_share_budget_without_charging_rejected_keys() {
        let rates = RateLimit::new(4, 2);
        let a = "127.0.0.1".parse().unwrap();
        let b = "127.0.0.2".parse().unwrap();
        for _ in 0..2 {
            rates.take("one", Some((a, 3))).unwrap();
        }
        assert_eq!(rates.take("one", Some((a, 3))), Err(BUSY));
        rates.take("two", Some((a, 3))).unwrap();
        assert_eq!(rates.take("fresh", Some((a, 3))), Err(BUSY));
        rates.take("fresh", Some((b, 3))).unwrap();
        assert_eq!(rates.take("more", Some((b, 3))), Err(BUSY));
        assert_eq!(rates.state.lock().unwrap().principals.len(), 3);
        assert_eq!(rates.state.lock().unwrap().peers.len(), 2);
        rates.state.lock().unwrap().start -= Duration::from_secs(60);
        rates.take("one", Some((a, 3))).unwrap();
        assert_eq!(rates.state.lock().unwrap().principals.len(), 1);
    }

    #[tokio::test]
    async fn login_uses_canonical_socket_peer_even_with_forwarding_headers() -> Result<()> {
        let app = app(PgPool::connect_lazy(
            "postgres://postgres@127.0.0.1/unused",
        )?)?;
        let peer = Some("192.0.2.1".parse()?);
        for username in ["alice", "bob", "carol"] {
            for _ in 0..6 {
                drop(app.security.admit_login(username.into(), peer).unwrap());
            }
        }
        let request = Request::post("/login")
            .extension(ConnectInfo(
                "[::ffff:192.0.2.1]:4321".parse::<SocketAddr>()?,
            ))
            .header(header::ORIGIN, ORIGIN)
            .header(header::CONTENT_TYPE, "application/x-www-form-urlencoded")
            .header("forwarded", "for=198.51.100.2")
            .header("x-forwarded-for", "198.51.100.2")
            .body(Body::from("username=dave&password=fixture"))?;
        let response = routes().with_state(app.clone()).oneshot(request).await?;
        assert_eq!(response.status(), StatusCode::TOO_MANY_REQUESTS);
        assert_eq!(app.security.login_rate.state.lock().unwrap().total, 18);
        assert!(app
            .security
            .admit_login("dave".into(), Some("198.51.100.2".parse()?))
            .is_ok());
        Ok(())
    }

    #[test]
    fn origin_requires_exactly_one_configured_value() {
        let origin = "https://dokslifernia.example";
        let security = Security::new(origin.into()).unwrap();
        let mut headers = HeaderMap::new();
        assert!(security.origin(&headers).is_err());
        headers.append(header::ORIGIN, origin.parse().unwrap());
        assert!(security.origin(&headers).is_ok());
        headers.append(header::ORIGIN, "https://untrusted.example".parse().unwrap());
        assert!(security.origin(&headers).is_err());
    }

    #[sqlx::test(migrations = "../../migrations")]
    async fn logout_revokes_concurrent_rotation_without_revoking_other_sessions(
        db: PgPool,
    ) -> Result<()> {
        let account = Uuid::new_v4();
        sqlx::query("INSERT INTO accounts(id,username,password_hash,role) VALUES($1,'logout_fixture','unused','operator')")
            .bind(account).execute(&db).await?;

        let mut tx = db.begin().await?;
        let original = issue(&mut tx, account, None).await.unwrap();
        let other_login = issue(&mut tx, account, None).await.unwrap();
        tx.commit().await?;
        let headers = |token: &str| {
            let mut headers = HeaderMap::new();
            headers.insert(header::COOKIE, format!("{COOKIE}={token}").parse().unwrap());
            headers
        };
        let snapshot = session(&db, &headers(&original)).await.unwrap().unwrap();

        let mut rotate_tx = db.begin().await?;
        let replacement = rotate_locked(&mut rotate_tx, &snapshot).await.unwrap();
        // This models a logout that authenticated against the original token
        // while rotation was in flight, then reached its update after commit.
        let mut logout_tx = db.begin().await?;
        let revoke = async {
            lock_account_sessions(&mut logout_tx, account).await?;
            revoke_family(&mut logout_tx, snapshot.account, snapshot.family).await?;
            logout_tx.commit().await
        };
        let (revoked, rotated) = tokio::join!(revoke, rotate_tx.commit());
        rotated?;
        revoked?;
        assert!(session(&db, &headers(&original)).await.unwrap().is_none());
        assert!(session(&db, &headers(&replacement))
            .await
            .unwrap()
            .is_none());
        let remaining = session(&db, &headers(&other_login)).await.unwrap().unwrap();

        sqlx::query("UPDATE sessions SET idle_until=clock_timestamp()-interval '1 second' WHERE token_hash=$1")
            .bind(&remaining.token_hash).execute(&db).await?;
        let mut tx = db.begin().await?;
        assert_eq!(rotate_locked(&mut tx, &remaining).await, Err(UNAUTHORIZED));
        tx.rollback().await?;
        Ok(())
    }

    #[sqlx::test(migrations = "../../migrations")]
    async fn sign_in_replaces_a_presented_family_even_after_rotation(db: PgPool) -> Result<()> {
        let previous_account = Uuid::new_v4();
        let next_account = Uuid::new_v4();
        sqlx::query(
            "INSERT INTO accounts(id,username,password_hash,role)
             VALUES($1,'previous_user','unused','operator'),($2,'next_user','unused','operator')",
        )
        .bind(previous_account)
        .bind(next_account)
        .execute(&db)
        .await?;
        let mut tx = db.begin().await?;
        let original = issue(&mut tx, previous_account, None).await.unwrap();
        let separate = issue(&mut tx, previous_account, None).await.unwrap();
        tx.commit().await?;
        let cookie_headers = |token: &str| {
            let mut headers = HeaderMap::new();
            headers.insert(header::COOKIE, format!("{COOKIE}={token}").parse().unwrap());
            headers
        };
        let original_headers = cookie_headers(&original);
        let rotation = session(&db, &original_headers).await.unwrap().unwrap();
        let previous = presented_family(&db, &original_headers).await.unwrap();
        assert!(previous.is_some());

        let mut rotate_tx = db.begin().await?;
        let rotated = rotate_locked(&mut rotate_tx, &rotation).await.unwrap();
        let mut login_tx = db.begin().await?;
        let login = async {
            let issued = replace_session(&mut login_tx, next_account, previous)
                .await
                .unwrap();
            login_tx.commit().await?;
            Ok::<_, sqlx::Error>(issued)
        };
        let (issued, committed) = tokio::join!(login, rotate_tx.commit());
        committed?;
        assert!(session(&db, &original_headers).await.unwrap().is_none());
        assert!(session(&db, &cookie_headers(&rotated))
            .await
            .unwrap()
            .is_none());
        assert!(session(&db, &cookie_headers(&separate))
            .await
            .unwrap()
            .is_some());
        let new_session = session(&db, &cookie_headers(&issued?))
            .await
            .unwrap()
            .unwrap();
        assert_eq!(new_session.account, next_account);
        Ok(())
    }

    #[sqlx::test(migrations = "../../migrations")]
    async fn login_csrf_privilege_rotation_logout_and_expiry(db: PgPool) -> Result<()> {
        let user = Uuid::new_v4();
        let password = "a-test-password-that-stays-in-the-test";
        let password_hash = hash_password(password)?;
        assert!(password_hash.starts_with("$argon2id$v=19$"));
        sqlx::query("INSERT INTO accounts(id,username,password_hash,role) VALUES($1,'analyst',$2,'operator')")
            .bind(user).bind(password_hash).execute(&db).await?;
        let router = routes().with_state(app(db.clone())?);
        let login = |origin: &str| {
            Request::post("/login")
                .header(header::ORIGIN, origin)
                .header(header::CONTENT_TYPE, "application/x-www-form-urlencoded")
                .body(Body::from(format!("username=analyst&password={password}")))
                .unwrap()
        };
        assert_eq!(
            router
                .clone()
                .oneshot(login("https://example.invalid"))
                .await?
                .status(),
            StatusCode::FORBIDDEN
        );
        let response = router.clone().oneshot(login(ORIGIN)).await?;
        assert_eq!(response.status(), StatusCode::SEE_OTHER);
        let set = response.headers()[header::SET_COOKIE].to_str()?;
        assert!(set.contains("Secure; HttpOnly; SameSite=Strict"));
        let login_cookie = set.split(';').next().unwrap();
        let mut headers = HeaderMap::new();
        headers.insert(header::COOKIE, login_cookie.parse()?);
        let active = session(&db, &headers).await.unwrap().unwrap();
        let revoke_path = format!("/api/admin/workers/{}/revoke", Uuid::new_v4());
        let request = |path: &str, csrf: &str| {
            Request::post(path)
                .header(header::ORIGIN, ORIGIN)
                .header(header::COOKIE, login_cookie)
                .header("x-csrf-token", csrf)
                .body(Body::empty())
                .unwrap()
        };
        assert_eq!(
            router
                .clone()
                .oneshot(request(&revoke_path, &active.csrf))
                .await?
                .status(),
            StatusCode::FORBIDDEN
        );
        let rotation = "/api/session/rotate";
        let mut ambiguous = request(rotation, &active.csrf);
        ambiguous
            .headers_mut()
            .append("x-csrf-token", HeaderValue::from_static("other"));
        assert_eq!(
            router.clone().oneshot(ambiguous).await?.status(),
            StatusCode::FORBIDDEN
        );
        assert!(session(&db, &headers).await.unwrap().is_some());
        assert_eq!(
            router
                .clone()
                .oneshot(request(rotation, "invalid"))
                .await?
                .status(),
            StatusCode::FORBIDDEN
        );
        let rotated = router
            .clone()
            .oneshot(request(rotation, &active.csrf))
            .await?;
        assert_eq!(rotated.status(), StatusCode::NO_CONTENT);
        assert!(session(&db, &headers).await.unwrap().is_none());
        let new_cookie = rotated.headers()[header::SET_COOKIE]
            .to_str()?
            .split(';')
            .next()
            .unwrap();
        assert_ne!(new_cookie, login_cookie);
        headers.insert(header::COOKIE, new_cookie.parse()?);
        let replacement = session(&db, &headers).await.unwrap().unwrap();
        let logout = Request::post("/logout")
            .header(header::ORIGIN, ORIGIN)
            .header(header::COOKIE, new_cookie)
            .header(header::CONTENT_TYPE, "application/x-www-form-urlencoded")
            .body(Body::from(format!("csrf={}", replacement.csrf)))?;
        assert_eq!(
            router.clone().oneshot(logout).await?.status(),
            StatusCode::SEE_OTHER
        );
        assert!(session(&db, &headers).await.unwrap().is_none());
        let next = router.oneshot(login(ORIGIN)).await?;
        headers.insert(
            header::COOKIE,
            next.headers()[header::SET_COOKIE]
                .to_str()?
                .split(';')
                .next()
                .unwrap()
                .parse()?,
        );
        sqlx::query("UPDATE sessions SET idle_until=clock_timestamp()-interval '1 second' WHERE account_id=$1")
            .bind(user).execute(&db).await?;
        assert!(session(&db, &headers).await.unwrap().is_none());
        Ok(())
    }
}
