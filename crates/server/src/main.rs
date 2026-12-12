mod auth;
mod cases;
mod collection;
mod jobs;
mod web;

use axum::{
    extract::{DefaultBodyLimit, Multipart, State},
    http::{HeaderMap, HeaderValue, StatusCode},
    response::{Html, IntoResponse, Response},
    routing::{get, post},
    Json, Router,
};
use dokslifernia_core::{
    sandbox::{ParseError, Parser},
    MAX_BYTES,
};
use dokslifernia_server::search;
use sqlx::PgPool;
use std::{sync::Arc, time::Duration};
use tokio::time::{timeout_at, Instant};
use tower_http::set_header::SetResponseHeaderLayer;
use uuid::Uuid;
#[derive(Clone)]
struct App {
    db: PgPool,
    parser: Parser,
    security: Arc<auth::Security>,
}
type ApiError = (StatusCode, &'static str);
const UPLOAD_TIMEOUT: Duration = Duration::from_secs(5);
const UPLOAD_TIMED_OUT: ApiError = (StatusCode::REQUEST_TIMEOUT, "upload timed out");
#[tokio::main(flavor = "multi_thread", worker_threads = 2)]
async fn main() -> anyhow::Result<()> {
    tracing_subscriber::fmt().json().with_target(false).init();
    let db = sqlx::postgres::PgPoolOptions::new()
        .max_connections(8)
        .acquire_timeout(std::time::Duration::from_secs(3))
        .connect(&std::env::var("DATABASE_URL")?)
        .await?;
    let args: Vec<_> = std::env::args().skip(1).collect();
    match args.as_slice() {
        [verb] if verb == "migrate" => {
            sqlx::migrate!("../../migrations").run(&db).await?;
            return Ok(());
        }
        [verb, path] if matches!(verb.as_str(), "import" | "refresh-perceptual") =>
            return collection::import(&db, path.as_ref(), verb == "refresh-perceptual").await,
        [verb, id, generation, path] if verb == "redrive-job" =>
            return collection::redrive(&db, id.parse()?, generation.parse()?, path.as_ref()).await,
        [verb, id] if verb == "delete-source" => {
            return collection::delete_source(&db, id.parse()?).await
        }
        [verb] if verb == "create-worker" => return jobs::provision(&db).await,
        [verb, id] if verb == "revoke-worker" => return jobs::revoke(&db, id.parse()?).await,
        [verb, username, role, clearance] if verb == "create-account" =>
            return auth::create_account(&db, username, role, clearance.parse()?).await,
        [verb, id] if verb == "disable-account" => return auth::revoke_account(&db, id.parse()?).await,
        [] => (),
        _ => anyhow::bail!("expected migrate, import, refresh-perceptual, redrive-job, delete-source, create-worker, revoke-worker, create-account, or disable-account"),
    }
    let port = std::env::var("DOKSLIFERNIA_PORT").map_or(Ok(3000), |value| value.parse::<u16>())?;
    let origin =
        std::env::var("DOKSLIFERNIA_ORIGIN").unwrap_or_else(|_| format!("http://127.0.0.1:{port}"));
    let parser = Parser::from_env()?;
    parser.check().await?;
    let app = Router::new()
        .route("/", get(home))
        .merge(probes())
        .route("/api/investigate", post(api_investigate))
        .route("/investigate", post(web_investigate))
        .route("/assets/app.css", get(web::stylesheet))
        .route("/assets/htmx.min.js", get(web::htmx))
        .route("/assets/app.js", get(web::javascript))
        .layer(DefaultBodyLimit::max(MAX_BYTES + 65536))
        .merge(jobs::routes())
        .merge(auth::routes())
        .merge(cases::routes())
        .layer(tower_http::timeout::TimeoutLayer::with_status_code(
            StatusCode::REQUEST_TIMEOUT, std::time::Duration::from_secs(15),
        ))
        .layer(SetResponseHeaderLayer::overriding(
            axum::http::header::REFERRER_POLICY,
            // Same-origin form navigations need a non-opaque Origin for CSRF checks.
            HeaderValue::from_static("same-origin"),
        ))
        .layer(SetResponseHeaderLayer::overriding(
            axum::http::header::CACHE_CONTROL,
            HeaderValue::from_static("no-store"),
        ))
        .layer(SetResponseHeaderLayer::overriding(
            axum::http::header::CONTENT_SECURITY_POLICY,
            HeaderValue::from_static("default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"),
        ))
        .layer(SetResponseHeaderLayer::overriding(
            axum::http::header::X_CONTENT_TYPE_OPTIONS,
            HeaderValue::from_static("nosniff"),
        ))
        .with_state(App {
            db,
            parser,
            security: Arc::new(auth::Security::new(origin)?),
        });
    let listener = tokio::net::TcpListener::bind((std::net::Ipv4Addr::LOCALHOST, port)).await?;
    axum::serve(
        listener,
        app.into_make_service_with_connect_info::<std::net::SocketAddr>(),
    )
    .with_graceful_shutdown(shutdown())
    .await?;
    Ok(())
}

fn probes() -> Router<App> {
    Router::new()
        .route("/health", get(|| async { "ok" }))
        .route("/ready", get(ready))
}

async fn ready(State(app): State<App>) -> StatusCode {
    let query = sqlx::query_scalar::<_, i32>("SELECT 1").fetch_one(&app.db);
    match tokio::time::timeout(Duration::from_secs(1), query).await {
        Ok(Ok(1)) => StatusCode::OK,
        _ => StatusCode::SERVICE_UNAVAILABLE,
    }
}

async fn home(State(app): State<App>, headers: HeaderMap) -> Result<Response, ApiError> {
    Ok(match auth::session(&app.db, &headers).await? {
        Some(session) => web::index(None, &session.csrf)?.into_response(),
        None => web::login(None)?.into_response(),
    })
}

async fn api_investigate(
    State(app): State<App>,
    session: auth::Session,
    headers: HeaderMap,
    form: Multipart,
) -> Result<Json<search::Report>, ApiError> {
    app.security.origin(&headers)?;
    session.csrf(auth::header_csrf(&headers))?;
    investigate(&app, session.account, form, Instant::now() + UPLOAD_TIMEOUT)
        .await
        .map(Json)
}

async fn web_investigate(
    State(app): State<App>,
    session: auth::Session,
    headers: HeaderMap,
    mut form: Multipart,
) -> Result<Html<String>, ApiError> {
    app.security.origin(&headers)?;
    let deadline = Instant::now() + UPLOAD_TIMEOUT;
    timeout_at(deadline, check_form_csrf(&session, &mut form))
        .await
        .map_err(|_| UPLOAD_TIMED_OUT)??;
    let report = investigate(&app, session.account, form, deadline).await?;
    web::report(
        &report,
        headers
            .get("hx-request")
            .is_some_and(|value| value == "true"),
        &session.csrf,
    )
}

async fn check_form_csrf(session: &auth::Session, form: &mut Multipart) -> Result<(), ApiError> {
    let field = form
        .next_field()
        .await
        .map_err(|_| (StatusCode::BAD_REQUEST, "invalid upload"))?
        .ok_or((StatusCode::FORBIDDEN, "missing form token"))?;
    if field.name() != Some("csrf") {
        return Err((StatusCode::FORBIDDEN, "missing form token"));
    }
    let mut field = field;
    let mut csrf = Vec::new();
    while let Some(chunk) = field
        .chunk()
        .await
        .map_err(|_| (StatusCode::BAD_REQUEST, "invalid upload"))?
    {
        if csrf.len() + chunk.len() > 64 {
            return Err((StatusCode::FORBIDDEN, "invalid form token"));
        }
        csrf.extend_from_slice(&chunk);
    }
    session.csrf(std::str::from_utf8(&csrf).ok())
}

async fn read_image(mut form: Multipart) -> Result<axum::body::Bytes, ApiError> {
    let field = form
        .next_field()
        .await
        .map_err(|_| (StatusCode::BAD_REQUEST, "invalid upload"))?
        .ok_or((StatusCode::BAD_REQUEST, "missing image"))?;
    if field.name() != Some("image") {
        return Err((StatusCode::BAD_REQUEST, "expected image"));
    }
    let bytes = field
        .bytes()
        .await
        .map_err(|_| (StatusCode::BAD_REQUEST, "invalid image"))?;
    if form
        .next_field()
        .await
        .map_err(|_| (StatusCode::BAD_REQUEST, "invalid upload"))?
        .is_some()
    {
        return Err((StatusCode::BAD_REQUEST, "expected one image"));
    }
    Ok(bytes)
}

async fn investigate(
    app: &App,
    account: Uuid,
    form: Multipart,
    upload_deadline: Instant,
) -> Result<search::Report, ApiError> {
    let _permit = app.security.admit_query(account)?;
    let bytes = timeout_at(upload_deadline, read_image(form))
        .await
        .map_err(|_| UPLOAD_TIMED_OUT)??;
    let evidence = app
        .parser
        .inspect(&bytes)
        .await
        .map_err(|error| match error {
            ParseError::Invalid => (StatusCode::BAD_REQUEST, "unsupported or invalid image"),
            ParseError::Unavailable => (
                StatusCode::SERVICE_UNAVAILABLE,
                "analysis unavailable or resource limit exceeded",
            ),
        })?;
    let report = search::investigate(&app.db, evidence)
        .await
        .map_err(|_| (StatusCode::SERVICE_UNAVAILABLE, "search unavailable"))?;
    let audit_error = (StatusCode::SERVICE_UNAVAILABLE, "audit unavailable");
    let mut tx = app.db.begin().await.map_err(|_| audit_error)?;
    auth::audit(&mut tx, &account.to_string(), "image.investigate", None)
        .await
        .map_err(|_| audit_error)?;
    tx.commit().await.map_err(|_| audit_error)?;
    Ok(report)
}

async fn shutdown() {
    #[cfg(unix)]
    {
        if let Ok(mut terminate) =
            tokio::signal::unix::signal(tokio::signal::unix::SignalKind::terminate())
        {
            tokio::select! {
                _ = tokio::signal::ctrl_c() => (),
                _ = terminate.recv() => (),
            }
            return;
        }
    }
    let _ = tokio::signal::ctrl_c().await;
}

#[cfg(test)]
mod tests {
    use super::*;
    use axum::{body::Body, http::Request};
    use tokio::io::{AsyncReadExt, AsyncWriteExt};
    use tower::ServiceExt;

    #[tokio::test]
    async fn stalled_multipart_times_out_and_releases_the_query_slot() -> anyhow::Result<()> {
        let app = App {
            db: PgPool::connect_lazy("postgres://postgres@127.0.0.1/unused")?,
            parser: Parser::without_anchors(std::path::Path::new("/unavailable")),
            security: Arc::new(auth::Security::new("http://127.0.0.1:3000".into())?),
        };
        let router = Router::new()
            .route(
                "/",
                post(|State(app): State<App>, form: Multipart| async move {
                    investigate(
                        &app,
                        Uuid::new_v4(),
                        form,
                        Instant::now() + Duration::from_millis(200),
                    )
                    .await
                    .map(Json)
                }),
            )
            .with_state(app.clone());
        let listener = tokio::net::TcpListener::bind("127.0.0.1:0").await?;
        let address = listener.local_addr()?;
        let server = tokio::spawn(async move { axum::serve(listener, router).await });
        let mut stream = tokio::net::TcpStream::connect(address).await?;
        stream.write_all(b"POST / HTTP/1.1\r\nHost: localhost\r\nContent-Type: multipart/form-data; boundary=test\r\nContent-Length: 1024\r\n\r\n--test\r\nContent-Disposition: form-data; name=\"image\"\r\n\r\nincomplete").await?;
        let mut status = [0; 12];
        tokio::time::timeout(Duration::from_secs(3), stream.read_exact(&mut status)).await??;
        assert_eq!(&status, b"HTTP/1.1 408");
        assert!(app.security.admit_query(Uuid::new_v4()).is_ok());
        server.abort();
        Ok(())
    }

    #[sqlx::test(migrations = "../../migrations")]
    async fn readiness_requires_database_but_liveness_does_not(db: PgPool) -> anyhow::Result<()> {
        let app = probes().with_state(App {
            db: db.clone(),
            parser: Parser::without_anchors(std::path::Path::new("/unavailable")),
            security: Arc::new(auth::Security::new("http://127.0.0.1:3000".into())?),
        });
        for (path, expected) in [("/ready", StatusCode::OK), ("/health", StatusCode::OK)] {
            let request = Request::builder().uri(path).body(Body::empty())?;
            assert_eq!(app.clone().oneshot(request).await?.status(), expected);
        }
        db.close().await;
        for (path, expected) in [
            ("/ready", StatusCode::SERVICE_UNAVAILABLE),
            ("/health", StatusCode::OK),
        ] {
            let request = Request::builder().uri(path).body(Body::empty())?;
            assert_eq!(app.clone().oneshot(request).await?.status(), expected);
        }
        Ok(())
    }
}
