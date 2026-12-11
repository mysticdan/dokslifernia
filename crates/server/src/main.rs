mod collection;
mod search;
mod web;

use axum::{
    extract::{DefaultBodyLimit, Multipart, State},
    http::{HeaderMap, HeaderValue, StatusCode},
    response::Html,
    routing::{get, post},
    Json, Router,
};
use dokslifernia_core::{inspect, MAX_BYTES};
use sqlx::PgPool;
use std::sync::Arc;
use tokio::sync::Semaphore;
use tower_http::set_header::SetResponseHeaderLayer;
#[derive(Clone)]
struct App {
    db: PgPool,
    slots: Arc<Semaphore>,
}
type ApiError = (StatusCode, &'static str);
#[tokio::main]
async fn main() -> anyhow::Result<()> {
    let db = PgPool::connect(&std::env::var("DATABASE_URL")?).await?;
    sqlx::migrate!("../../migrations").run(&db).await?;
    let args: Vec<_> = std::env::args().skip(1).collect();
    match args.as_slice() {
        [verb, path] if verb == "import" => return collection::import(&db, path.as_ref()).await,
        [verb, id] if verb == "delete-source" => {
            return collection::delete_source(&db, id.parse()?).await
        }
        [] => (),
        _ => anyhow::bail!("expected import MANIFEST or delete-source SOURCE_ID"),
    }
    let app = Router::new()
        .route("/", get(home))
        .route("/health", get(|| async { "ok" }))
        .route("/api/investigate", post(api_investigate))
        .route("/investigate", post(web_investigate))
        .route("/assets/app.css", get(web::stylesheet))
        .route("/assets/htmx.min.js", get(web::htmx))
        .route("/assets/app.js", get(web::javascript))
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
        .layer(DefaultBodyLimit::max(MAX_BYTES + 65536))
        .with_state(App {
            db,
            slots: Arc::new(Semaphore::new(1)),
        });
    let listener = tokio::net::TcpListener::bind("127.0.0.1:8080").await?;
    axum::serve(listener, app).await?;
    Ok(())
}
async fn home() -> Result<Html<String>, ApiError> {
    web::index(None)
}

async fn api_investigate(
    State(app): State<App>,
    form: Multipart,
) -> Result<Json<search::Report>, ApiError> {
    investigate(app, form).await.map(Json)
}

async fn web_investigate(
    State(app): State<App>,
    headers: HeaderMap,
    form: Multipart,
) -> Result<Html<String>, ApiError> {
    let report = investigate(app, form).await?;
    web::report(
        &report,
        headers
            .get("hx-request")
            .is_some_and(|value| value == "true"),
    )
}

async fn investigate(app: App, mut form: Multipart) -> Result<search::Report, ApiError> {
    let permit = app
        .slots
        .clone()
        .try_acquire_owned()
        .map_err(|_| (StatusCode::TOO_MANY_REQUESTS, "analysis busy"))?;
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
    let evidence = tokio::task::spawn_blocking(move || {
        let _permit = permit;
        inspect(&bytes)
    })
    .await
    .map_err(|_| (StatusCode::INTERNAL_SERVER_ERROR, "analysis failed"))?
    .map_err(|_| (StatusCode::BAD_REQUEST, "unsupported or invalid image"))?;
    search::investigate(&app.db, evidence)
        .await
        .map_err(|_| (StatusCode::SERVICE_UNAVAILABLE, "search unavailable"))
}
