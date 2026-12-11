mod collection;

use axum::{
    extract::{DefaultBodyLimit, Multipart, State},
    http::StatusCode,
    response::Html,
    routing::{get, post},
    Json, Router,
};
use dokslifernia_core::{inspect, ALGORITHM, MAX_BYTES};
use serde_json::{json, Value};
use sqlx::{PgPool, Row};
use std::sync::Arc;
use tokio::sync::Semaphore;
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
        .route("/api/investigate", post(investigate))
        .layer(DefaultBodyLimit::max(MAX_BYTES + 65536))
        .with_state(App {
            db,
            slots: Arc::new(Semaphore::new(1)),
        });
    let listener = tokio::net::TcpListener::bind("127.0.0.1:8080").await?;
    axum::serve(listener, app).await?;
    Ok(())
}
async fn home() -> Html<&'static str> {
    Html(include_str!("../../../templates/index.html"))
}
async fn investigate(State(app): State<App>, mut form: Multipart) -> Result<Json<Value>, ApiError> {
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
    let rows=sqlx::query("SELECT a.sha256,s.source_url,s.license,o.first_observed_at::text AS observed, CASE WHEN a.sha256=$3 THEN 0 ELSE bit_count((a.fingerprint # $1)::bit(64)) END AS distance FROM assets a JOIN observations o ON o.sha256=a.sha256 JOIN sources s ON s.id=o.source_id WHERE s.authorized AND (a.sha256=$3 OR (a.algorithm=$2 AND bit_count((a.fingerprint # $1)::bit(64))<=8)) ORDER BY (a.sha256=$3) DESC,distance,a.sha256,s.id LIMIT 50")
 .bind(evidence.fingerprint).bind(ALGORITHM).bind(&evidence.sha256).fetch_all(&app.db).await.map_err(|_|(StatusCode::SERVICE_UNAVAILABLE,"search unavailable"))?;
    let matches:Vec<Value>=rows.iter().map(|r|json!({"sha256":r.get::<String,_>("sha256"),"source_url":r.get::<String,_>("source_url"),"license":r.get::<String,_>("license"),"first_observed_at":r.get::<String,_>("observed"),"distance":r.get::<i64,_>("distance")})).collect();
    Ok(Json(
        json!({"schema_version":"0.1","evidence":evidence,"matches":matches,"factual_authenticity":"undetermined","limitations":["Prototype; threshold not calibrated","Limited authorized index","Observation time is not original publication time","Metadata is unverified","C2PA validation is local and does not fetch remote manifests or check live revocation"]}),
    ))
}
