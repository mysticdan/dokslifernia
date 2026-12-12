use crate::ApiError;
use askama::Template;
use axum::{
    http::{header, StatusCode},
    response::Html,
};
use dokslifernia_core::provenance::Provenance;
use dokslifernia_server::search::Report;

const TEMPLATE_ERROR: ApiError = (StatusCode::INTERNAL_SERVER_ERROR, "could not render report");

#[derive(Template)]
#[template(path = "index.html")]
struct Index<'a> {
    report: Option<&'a str>,
    csrf: &'a str,
}

#[derive(Template)]
#[template(path = "report.html")]
struct ReportView<'a> {
    report: &'a Report,
    provenance: &'static str,
    export: String,
}

pub fn index<'a>(report: Option<&'a str>, csrf: &'a str) -> Result<Html<String>, ApiError> {
    Index { report, csrf }
        .render()
        .map(Html)
        .map_err(|_| TEMPLATE_ERROR)
}

pub fn report(report: &Report, partial: bool, csrf: &str) -> Result<Html<String>, ApiError> {
    let provenance = match report.evidence.provenance {
        Provenance::NotPresent => {
            "No embedded C2PA claim was found. This establishes no finding about manipulation."
        }
        Provenance::Indeterminate => {
            "The verifier could not determine claim validity. A remote claim may be unavailable."
        }
        Provenance::Invalid => "The C2PA validator rejected the claim or its binding.",
        Provenance::Valid => {
            "The C2PA claim validated. Its signer was not trusted under the configured policy."
        }
        Provenance::Trusted => {
            "The C2PA claim validated and its signer met the configured trust policy."
        }
    };
    let rendered = ReportView {
        report,
        provenance,
        export: serde_json::to_string_pretty(report).map_err(|_| TEMPLATE_ERROR)?,
    }
    .render()
    .map_err(|_| TEMPLATE_ERROR)?;
    if partial {
        Ok(Html(rendered))
    } else {
        index(Some(&rendered), csrf)
    }
}

#[derive(Template)]
#[template(path = "login.html")]
struct Login<'a> {
    error: Option<&'a str>,
}

pub fn login(error: Option<&str>) -> Result<Html<String>, ApiError> {
    Login { error }
        .render()
        .map(Html)
        .map_err(|_| TEMPLATE_ERROR)
}

pub async fn stylesheet() -> ([(header::HeaderName, &'static str); 1], &'static str) {
    (
        [(header::CONTENT_TYPE, "text/css; charset=utf-8")],
        include_str!("../../../static/app.css"),
    )
}

pub async fn htmx() -> ([(header::HeaderName, &'static str); 1], &'static str) {
    (
        [(header::CONTENT_TYPE, "text/javascript; charset=utf-8")],
        include_str!("../../../static/htmx.min.js"),
    )
}

pub async fn javascript() -> ([(header::HeaderName, &'static str); 1], &'static str) {
    (
        [(header::CONTENT_TYPE, "text/javascript; charset=utf-8")],
        include_str!("../../../static/app.js"),
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    use dokslifernia_core::{Evidence, ALGORITHM};

    #[test]
    fn escapes_metadata_in_html_and_export() {
        let report_data = Report {
            schema_version: "0.2",
            evidence: Evidence {
                sha256: "0".repeat(64),
                fingerprint: 0,
                algorithm: ALGORITHM.into(),
                format: "Png".into(),
                width: 4,
                height: 4,
                metadata_claims: vec![(
                    "Make".into(),
                    "</textarea><script>alert(1)</script>".into(),
                )],
                provenance: Provenance::NotPresent,
                provenance_details: None,
                low_information: None,
            },
            matches: Vec::new(),
            factual_authenticity: "undetermined",
            perceptual_search: false,
            limitations: &[],
        };
        let rendered = report(&report_data, false, "token").unwrap().0;
        assert!(rendered.contains("alert(1)"));
        assert!(!rendered.contains("<script>alert(1)</script>"));
        assert!(rendered.contains("No matching assets"));
    }
}
