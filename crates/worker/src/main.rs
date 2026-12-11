use anyhow::{ensure, Context, Result};
use dokslifernia_core::{
    protocol::Outcome,
    sandbox::{ParseError, Parser},
    MAX_BYTES,
};
use reqwest::{Client, StatusCode, Url};
use std::time::Duration;
use uuid::Uuid;

struct Worker {
    client: Client,
    base: Url,
    token: String,
    parser: Parser,
}

struct Assignment {
    id: Uuid,
    generation: i64,
    bytes: Vec<u8>,
}

#[tokio::main(flavor = "current_thread")]
async fn main() -> Result<()> {
    tracing_subscriber::fmt().with_target(false).init();
    let base = Url::parse(&std::env::var("DOKSLIFERNIA_INTERNAL_URL")?)?;
    ensure!(
        base.username().is_empty()
            && base.password().is_none()
            && base.query().is_none()
            && base.fragment().is_none()
            && base.path() == "/"
            && (base.scheme() == "https"
                || (base.scheme() == "http"
                    && matches!(base.host_str(), Some("127.0.0.1" | "[::1]")))),
        "worker API requires an HTTPS origin or numeric loopback HTTP origin"
    );
    let token = std::env::var("DOKSLIFERNIA_WORKER_TOKEN")?;
    ensure!(
        token.len() == 64 && token.bytes().all(|c| c.is_ascii_hexdigit()),
        "invalid worker token"
    );
    let parser = Parser::from_env()?;
    parser.check().await?;
    let mut client = Client::builder()
        .no_proxy()
        .redirect(reqwest::redirect::Policy::none())
        .connect_timeout(Duration::from_secs(3))
        .timeout(Duration::from_secs(8));
    if let Some(path) = std::env::var_os("DOKSLIFERNIA_WORKER_CA") {
        use std::io::Read;
        let mut pem = Vec::new();
        std::fs::File::open(path)?
            .take(64 * 1024 + 1)
            .read_to_end(&mut pem)?;
        ensure!(
            base.scheme() == "https" && pem.len() <= 64 * 1024,
            "invalid worker CA configuration"
        );
        let certificates = reqwest::Certificate::from_pem_bundle(&pem)?;
        ensure!(!certificates.is_empty(), "worker CA bundle is empty");
        for certificate in certificates {
            client = client.add_root_certificate(certificate);
        }
    }
    let worker = Worker {
        parser,
        client: client.build()?,
        base,
        token,
    };
    let stop = shutdown();
    tokio::pin!(stop);
    loop {
        let claimed = tokio::select! {
            _ = &mut stop => return Ok(()),
            claim = worker.claim() => claim,
        };
        match claimed {
            Ok(Some(assignment)) => {
                let active = worker.process(assignment);
                tokio::pin!(active);
                let outcome = tokio::select! {
                    _ = &mut stop => {
                        if let Err(error) = active.await {
                            tracing::warn!(%error, "assignment interrupted during shutdown");
                        }
                        return Ok(())
                    }
                    outcome = &mut active => outcome,
                };
                match outcome {
                    Ok(()) => continue,
                    Err(error) => {
                        tracing::warn!(%error, "assignment failed; lease recovery remains available")
                    }
                }
            }
            Ok(None) => (),
            Err(error) => tracing::warn!(%error, "claim failed"),
        }
        tokio::select! {
            _ = &mut stop => return Ok(()),
            _ = tokio::time::sleep(Duration::from_secs(1)) => (),
        }
    }
}

impl Worker {
    fn request(&self, path: &str) -> Result<reqwest::RequestBuilder> {
        Ok(self
            .client
            .post(self.base.join(path)?)
            .bearer_auth(&self.token))
    }

    async fn claim(&self) -> Result<Option<Assignment>> {
        let mut response = self.request("/internal/v1/claim")?.send().await?;
        if response.status() == StatusCode::NO_CONTENT {
            return Ok(None);
        }
        ensure!(
            response.status() == StatusCode::OK,
            "claim returned {}",
            response.status()
        );
        let id = response
            .headers()
            .get("x-job-id")
            .context("missing assignment id")?
            .to_str()?
            .parse()?;
        let generation = response
            .headers()
            .get("x-generation")
            .context("missing generation")?
            .to_str()?
            .parse()?;
        let mut bytes = Vec::new();
        while let Some(chunk) = response.chunk().await? {
            ensure!(
                bytes.len() + chunk.len() <= MAX_BYTES,
                "assignment exceeds payload limit"
            );
            bytes.extend_from_slice(&chunk);
        }
        Ok(Some(Assignment {
            id,
            generation,
            bytes,
        }))
    }

    async fn process(&self, assignment: Assignment) -> Result<()> {
        let Assignment {
            id,
            generation,
            bytes,
        } = assignment;
        let endpoint = format!("/internal/v1/jobs/{id}/{generation}");
        let analysis = self.parser.inspect(&bytes);
        tokio::pin!(analysis);
        let mut heartbeat = tokio::time::interval_at(
            tokio::time::Instant::now() + Duration::from_secs(5),
            Duration::from_secs(5),
        );
        heartbeat.set_missed_tick_behavior(tokio::time::MissedTickBehavior::Delay);
        let outcome = loop {
            tokio::select! {
                result = &mut analysis => break match result {
                    Ok(evidence) => Outcome::Evidence(evidence),
                    Err(ParseError::Invalid) => Outcome::Invalid,
                    Err(ParseError::Unavailable) => Outcome::Retry,
                },
                _ = heartbeat.tick() => {
                    let response = self.request(&format!("{endpoint}/renew"))?.send().await;
                    if !response.is_ok_and(|res| res.status() == StatusCode::NO_CONTENT) {
                        anyhow::bail!("worker could not renew assignment");
                    }
                }
            }
        };
        for attempt in 0..2 {
            let result = self
                .request(&format!("{endpoint}/finish"))?
                .json(&outcome)
                .send()
                .await;
            match result {
                Ok(response) if response.status() == StatusCode::NO_CONTENT => return Ok(()),
                Ok(response) if !response.status().is_server_error() => {
                    anyhow::bail!("completion returned {}", response.status())
                }
                Err(error) if attempt == 1 => return Err(error.into()),
                _ => (),
            }
        }
        anyhow::bail!("completion unavailable")
    }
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
