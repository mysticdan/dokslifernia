use crate::{
    auth::{self, Session},
    ApiError, App,
};
use axum::{
    extract::{DefaultBodyLimit, Path, State},
    http::{HeaderMap, StatusCode},
    routing::{get, put},
    Json, Router,
};
use serde::{Deserialize, Serialize};
use sqlx::{Postgres, Transaction};
use uuid::Uuid;

const HIDDEN: ApiError = (StatusCode::NOT_FOUND, "case unavailable");
const INVALID: ApiError = (StatusCode::BAD_REQUEST, "invalid case input");

#[derive(Serialize, sqlx::FromRow)]
struct Case {
    id: Uuid,
    owner_id: Uuid,
    title: String,
    notes: String,
    sensitivity: i16,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Draft {
    title: String,
    notes: String,
    sensitivity: i16,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Notes {
    notes: String,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields, rename_all = "lowercase")]
enum Relationship {
    Viewer,
    Editor,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Membership {
    relationship: Relationship,
}

pub fn routes() -> Router<App> {
    Router::new()
        .route("/api/cases", get(list).post(create))
        .route("/api/cases/{id}", get(read).patch(edit).delete(remove))
        .route(
            "/api/cases/{id}/members/{account}",
            put(grant).delete(revoke),
        )
        .layer(DefaultBodyLimit::max(32 * 1024))
}

fn db(error: sqlx::Error) -> ApiError {
    tracing::warn!(%error, "case database operation failed");
    (StatusCode::SERVICE_UNAVAILABLE, "case service unavailable")
}

fn check_mutation(app: &App, session: &Session, headers: &HeaderMap) -> Result<(), ApiError> {
    app.security.origin(headers)?;
    session.csrf(auth::header_csrf(headers))
}

fn valid_notes(notes: &str) -> bool {
    notes.len() <= 8192
        && !notes
            .chars()
            .any(|c| c.is_control() && !matches!(c, '\n' | '\t'))
}

async fn list(State(app): State<App>, session: Session) -> Result<Json<Vec<Case>>, ApiError> {
    let cases = sqlx::query_as(
        "SELECT c.id,c.owner_id,c.title,'' AS notes,c.sensitivity FROM cases c
         WHERE c.sensitivity <= $2 AND (c.owner_id=$1 OR EXISTS
           (SELECT 1 FROM case_members m WHERE m.case_id=c.id AND m.account_id=$1))
         ORDER BY c.updated_at DESC,c.id LIMIT 100",
    )
    .bind(session.account)
    .bind(session.clearance)
    .fetch_all(&app.db)
    .await
    .map_err(db)?;
    Ok(Json(cases))
}

async fn create(
    State(app): State<App>,
    session: Session,
    headers: HeaderMap,
    Json(input): Json<Draft>,
) -> Result<(StatusCode, Json<Case>), ApiError> {
    check_mutation(&app, &session, &headers)?;
    if input.title.trim().is_empty()
        || input.title.len() > 200
        || input.title.chars().any(char::is_control)
        || !valid_notes(&input.notes)
        || !(0..=session.clearance).contains(&input.sensitivity)
    {
        return Err(INVALID);
    }
    let id = Uuid::new_v4();
    let mut tx = app.db.begin().await.map_err(db)?;
    let case = sqlx::query_as(
        "INSERT INTO cases(id,owner_id,title,notes,sensitivity) VALUES($1,$2,$3,$4,$5)
         RETURNING id,owner_id,title,notes,sensitivity",
    )
    .bind(id)
    .bind(session.account)
    .bind(input.title)
    .bind(input.notes)
    .bind(input.sensitivity)
    .fetch_one(&mut *tx)
    .await
    .map_err(db)?;
    audit(&mut tx, &session, "case.create", id).await?;
    tx.commit().await.map_err(db)?;
    Ok((StatusCode::CREATED, Json(case)))
}

async fn read(
    State(app): State<App>,
    session: Session,
    Path(id): Path<Uuid>,
) -> Result<Json<Case>, ApiError> {
    let mut tx = app.db.begin().await.map_err(db)?;
    let case = sqlx::query_as(
        "SELECT c.id,c.owner_id,c.title,c.notes,c.sensitivity FROM cases c
         WHERE c.id=$1 AND c.sensitivity<=$3 AND (c.owner_id=$2 OR EXISTS
           (SELECT 1 FROM case_members m WHERE m.case_id=c.id AND m.account_id=$2))",
    )
    .bind(id)
    .bind(session.account)
    .bind(session.clearance)
    .fetch_optional(&mut *tx)
    .await
    .map_err(db)?
    .ok_or(HIDDEN)?;
    audit(&mut tx, &session, "case.read", id).await?;
    tx.commit().await.map_err(db)?;
    Ok(Json(case))
}

async fn authorize(
    tx: &mut Transaction<'_, Postgres>,
    session: &Session,
    id: Uuid,
    owner_only: bool,
) -> Result<(), ApiError> {
    let owner: Uuid =
        sqlx::query_scalar("SELECT owner_id FROM cases WHERE id=$1 AND sensitivity<=$2 FOR UPDATE")
            .bind(id)
            .bind(session.clearance)
            .fetch_optional(&mut **tx)
            .await
            .map_err(db)?
            .ok_or(HIDDEN)?;
    if owner == session.account {
        return Ok(());
    }
    if !owner_only {
        let editor: bool = sqlx::query_scalar(
            "SELECT EXISTS(SELECT 1 FROM case_members WHERE case_id=$1 AND account_id=$2 AND relationship='editor')",
        ).bind(id).bind(session.account).fetch_one(&mut **tx).await.map_err(db)?;
        if editor {
            return Ok(());
        }
    }
    Err(HIDDEN)
}

async fn edit(
    State(app): State<App>,
    session: Session,
    Path(id): Path<Uuid>,
    headers: HeaderMap,
    Json(input): Json<Notes>,
) -> Result<StatusCode, ApiError> {
    check_mutation(&app, &session, &headers)?;
    if !valid_notes(&input.notes) {
        return Err(INVALID);
    }
    let mut tx = app.db.begin().await.map_err(db)?;
    authorize(&mut tx, &session, id, false).await?;
    sqlx::query("UPDATE cases SET notes=$2,updated_at=clock_timestamp() WHERE id=$1")
        .bind(id)
        .bind(input.notes)
        .execute(&mut *tx)
        .await
        .map_err(db)?;
    audit(&mut tx, &session, "case.edit", id).await?;
    tx.commit().await.map_err(db)?;
    Ok(StatusCode::NO_CONTENT)
}

async fn remove(
    State(app): State<App>,
    session: Session,
    Path(id): Path<Uuid>,
    headers: HeaderMap,
) -> Result<StatusCode, ApiError> {
    check_mutation(&app, &session, &headers)?;
    let mut tx = app.db.begin().await.map_err(db)?;
    authorize(&mut tx, &session, id, true).await?;
    sqlx::query("DELETE FROM cases WHERE id=$1")
        .bind(id)
        .execute(&mut *tx)
        .await
        .map_err(db)?;
    audit(&mut tx, &session, "case.delete", id).await?;
    tx.commit().await.map_err(db)?;
    Ok(StatusCode::NO_CONTENT)
}

async fn grant(
    State(app): State<App>,
    session: Session,
    Path((id, account)): Path<(Uuid, Uuid)>,
    headers: HeaderMap,
    Json(input): Json<Membership>,
) -> Result<StatusCode, ApiError> {
    check_mutation(&app, &session, &headers)?;
    let mut tx = app.db.begin().await.map_err(db)?;
    authorize(&mut tx, &session, id, true).await?;
    if account == session.account {
        return Err(INVALID);
    }
    let relationship = match input.relationship {
        Relationship::Viewer => "viewer",
        Relationship::Editor => "editor",
    };
    let changed = sqlx::query(
        "INSERT INTO case_members(case_id,account_id,relationship)
         SELECT c.id,a.id,$3 FROM accounts a CROSS JOIN cases c
         WHERE c.id=$1 AND a.id=$2 AND a.disabled_at IS NULL AND a.clearance>=c.sensitivity
         ON CONFLICT(case_id,account_id) DO UPDATE SET relationship=EXCLUDED.relationship",
    )
    .bind(id)
    .bind(account)
    .bind(relationship)
    .execute(&mut *tx)
    .await
    .map_err(db)?;
    if changed.rows_affected() == 0 {
        return Err(HIDDEN);
    }
    audit(&mut tx, &session, "case.member.grant", id).await?;
    tx.commit().await.map_err(db)?;
    Ok(StatusCode::NO_CONTENT)
}

async fn revoke(
    State(app): State<App>,
    session: Session,
    Path((id, account)): Path<(Uuid, Uuid)>,
    headers: HeaderMap,
) -> Result<StatusCode, ApiError> {
    check_mutation(&app, &session, &headers)?;
    let mut tx = app.db.begin().await.map_err(db)?;
    authorize(&mut tx, &session, id, true).await?;
    sqlx::query("DELETE FROM case_members WHERE case_id=$1 AND account_id=$2")
        .bind(id)
        .bind(account)
        .execute(&mut *tx)
        .await
        .map_err(db)?;
    audit(&mut tx, &session, "case.member.revoke", id).await?;
    tx.commit().await.map_err(db)?;
    Ok(StatusCode::NO_CONTENT)
}

async fn audit(
    tx: &mut Transaction<'_, Postgres>,
    session: &Session,
    action: &str,
    id: Uuid,
) -> Result<(), ApiError> {
    auth::audit(tx, &session.account.to_string(), action, Some(id))
        .await
        .map_err(db)
}

#[cfg(test)]
mod tests {
    use super::*;
    use axum::{
        body::{to_bytes, Body},
        http::{header, Request},
    };
    use dokslifernia_core::{sandbox::Parser, sha256};
    use serde_json::{json, Value};
    use sqlx::PgPool;
    use std::sync::Arc;
    use tower::ServiceExt;

    const ORIGIN: &str = "http://127.0.0.1:3000";
    const CSRF: &str = "e102f979a1f3b873f034f57ef7960eeb0c1d258dc1addfedbbdb5297c19a9dd0";

    async fn account(db: &PgPool, name: &str, role: &str, clearance: i16) -> (Uuid, String) {
        let id = Uuid::new_v4();
        let token = format!("{}{}", Uuid::new_v4().simple(), Uuid::new_v4().simple());
        sqlx::query("INSERT INTO accounts(id,username,password_hash,role,clearance) VALUES($1,$2,'fixture',$3,$4)")
            .bind(id).bind(name).bind(role).bind(clearance).execute(db).await.unwrap();
        sqlx::query("INSERT INTO sessions(token_hash,account_id,csrf_token,expires_at,idle_until)
                     VALUES($1,$2,$3,clock_timestamp()+interval '1 hour',clock_timestamp()+interval '1 hour')")
            .bind(sha256(token.as_bytes())).bind(id).bind(CSRF).execute(db).await.unwrap();
        (id, format!("__Host-dokslifernia={token}"))
    }

    async fn call(
        router: &Router,
        method: &str,
        path: &str,
        cookie: &str,
        json: Value,
    ) -> axum::response::Response {
        let request = Request::builder()
            .method(method)
            .uri(path)
            .header(header::ORIGIN, ORIGIN)
            .header(header::COOKIE, cookie)
            .header("x-csrf-token", CSRF)
            .header(header::CONTENT_TYPE, "application/json")
            .body(Body::from(json.to_string()))
            .unwrap();
        router.clone().oneshot(request).await.unwrap()
    }

    #[sqlx::test(migrations = "../../migrations")]
    async fn membership_ownership_clearance_and_no_admin_bypass(db: PgPool) -> anyhow::Result<()> {
        let (_, owner) = account(&db, "owner", "operator", 1).await;
        let (member_id, member) = account(&db, "member", "operator", 1).await;
        let (low_id, low) = account(&db, "limited", "operator", 0).await;
        let (_, admin) = account(&db, "administrator", "admin", 1).await;
        let router = routes().with_state(App {
            db: db.clone(),
            parser: Parser::without_anchors(std::path::Path::new("/unavailable")),
            security: Arc::new(auth::Security::new(ORIGIN.into())?),
        });
        let create = call(
            &router,
            "POST",
            "/api/cases",
            &owner,
            json!({"title":"Research","notes":"Private","sensitivity":1}),
        )
        .await;
        assert_eq!(create.status(), StatusCode::CREATED);
        let body: Value = serde_json::from_slice(&to_bytes(create.into_body(), 4096).await?)?;
        let path = format!("/api/cases/{}", body["id"].as_str().unwrap());
        let member_path = format!("{path}/members/{member_id}");
        let low_path = format!("{path}/members/{low_id}");
        for user in [&admin, &member, &low] {
            let listed = call(&router, "GET", "/api/cases", user, Value::Null).await;
            assert_eq!(listed.status(), StatusCode::OK);
            assert_eq!(&to_bytes(listed.into_body(), 4096).await?[..], b"[]");
        }
        for user in [&admin, &member, &low] {
            assert_eq!(
                call(&router, "GET", &path, user, Value::Null)
                    .await
                    .status(),
                StatusCode::NOT_FOUND
            );
        }
        assert_eq!(
            call(&router, "GET", &path, "", Value::Null).await.status(),
            StatusCode::UNAUTHORIZED
        );
        assert_eq!(
            call(
                &router,
                "PUT",
                &low_path,
                &owner,
                json!({"relationship":"viewer"})
            )
            .await
            .status(),
            StatusCode::NOT_FOUND
        );
        assert_eq!(
            call(
                &router,
                "PUT",
                &member_path,
                &owner,
                json!({"relationship":"viewer"})
            )
            .await
            .status(),
            StatusCode::NO_CONTENT
        );
        assert_eq!(
            call(&router, "GET", &path, &member, Value::Null)
                .await
                .status(),
            StatusCode::OK
        );
        assert_eq!(
            call(&router, "PATCH", &path, &member, json!({"notes":"Forged"}))
                .await
                .status(),
            StatusCode::NOT_FOUND
        );
        let persisted: (String, i64) =
            sqlx::query_as("SELECT notes,(SELECT count(*) FROM case_members) FROM cases")
                .fetch_one(&db)
                .await?;
        assert_eq!(persisted, ("Private".into(), 1));
        assert_eq!(
            call(
                &router,
                "PUT",
                &member_path,
                &owner,
                json!({"relationship":"editor"})
            )
            .await
            .status(),
            StatusCode::NO_CONTENT
        );
        assert_eq!(
            call(&router, "PATCH", &path, &member, json!({"notes":"Edited"}))
                .await
                .status(),
            StatusCode::NO_CONTENT
        );
        assert_eq!(
            call(&router, "DELETE", &path, &member, Value::Null)
                .await
                .status(),
            StatusCode::NOT_FOUND
        );
        assert_eq!(
            call(&router, "DELETE", &member_path, &owner, Value::Null)
                .await
                .status(),
            StatusCode::NO_CONTENT
        );
        assert_eq!(
            call(&router, "GET", &path, &member, Value::Null)
                .await
                .status(),
            StatusCode::NOT_FOUND
        );
        assert_eq!(
            call(&router, "DELETE", &path, &owner, Value::Null)
                .await
                .status(),
            StatusCode::NO_CONTENT
        );
        let counts: (i64, i64, i64) = sqlx::query_as(
            "SELECT (SELECT count(*) FROM cases),(SELECT count(*) FROM case_members),
                    (SELECT count(*) FROM audit_events WHERE action='case.edit')",
        )
        .fetch_one(&db)
        .await?;
        assert_eq!(counts, (0, 0, 1));
        Ok(())
    }
}
