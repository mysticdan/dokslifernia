use crate::{Evidence, MAX_BYTES};
use std::{
    path::{Path, PathBuf},
    sync::Arc,
    time::Duration,
};
use tokio::{
    io::{AsyncReadExt, AsyncWriteExt},
    process::Command,
};

const MAX_EVIDENCE_BYTES: usize = 32 * 1024;

#[derive(Clone)]
pub struct Parser {
    executable: PathBuf,
    anchors: Option<Arc<str>>,
}

#[derive(Debug, Copy, Clone, PartialEq, Eq)]
pub enum ParseError {
    Invalid,
    Unavailable,
}

impl Parser {
    pub fn from_env() -> anyhow::Result<Self> {
        let executable = match std::env::var_os("DOKSLIFERNIA_PARSER") {
            Some(path) => PathBuf::from(path).canonicalize()?,
            None => std::env::current_exe()?.with_file_name("dokslifernia-parser"),
        };
        let anchors = std::env::var_os("DOKSLIFERNIA_TRUST_ANCHORS")
            .map(|path| {
                use std::io::Read;
                let mut pem = String::new();
                std::fs::File::open(path)?
                    .take(64 * 1024 + 1)
                    .read_to_string(&mut pem)?;
                anyhow::ensure!(
                    pem.len() <= 64 * 1024 && !pem.is_empty(),
                    "invalid trust bundle size"
                );
                Ok::<Arc<str>, anyhow::Error>(pem.into())
            })
            .transpose()?;
        Ok(Self {
            executable,
            anchors,
        })
    }

    pub async fn check(&self) -> anyhow::Result<()> {
        let status = tokio::time::timeout(
            Duration::from_secs(3),
            self.command().arg("--self-check").status(),
        )
        .await??;
        anyhow::ensure!(status.success(), "parser security self-check failed");
        Ok(())
    }

    fn command(&self) -> Command {
        let mut cmd = Command::new(&self.executable);
        cmd.env_clear()
            .kill_on_drop(true)
            .stderr(std::process::Stdio::null());
        cmd
    }

    pub async fn inspect(&self, bytes: &[u8]) -> Result<Evidence, ParseError> {
        if bytes.len() > MAX_BYTES {
            return Err(ParseError::Invalid);
        }
        tokio::time::timeout(Duration::from_secs(3), self.run(bytes))
            .await
            .map_err(|_| ParseError::Unavailable)?
    }

    async fn run(&self, bytes: &[u8]) -> Result<Evidence, ParseError> {
        use std::process::Stdio;
        let mut cmd = self.command();
        if let Some(pem) = &self.anchors {
            cmd.env("DOKSLIFERNIA_PARSER_ANCHORS", pem.as_ref());
        }
        let mut child = cmd
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .spawn()
            .map_err(|_| ParseError::Unavailable)?;
        let mut input = child.stdin.take().ok_or(ParseError::Unavailable)?;
        let output = child.stdout.take().ok_or(ParseError::Unavailable)?;
        input
            .write_all(bytes)
            .await
            .map_err(|_| ParseError::Unavailable)?;
        drop(input);
        let mut encoded = Vec::new();
        output
            .take(MAX_EVIDENCE_BYTES as u64 + 1)
            .read_to_end(&mut encoded)
            .await
            .map_err(|_| ParseError::Unavailable)?;
        if encoded.len() > MAX_EVIDENCE_BYTES {
            return Err(ParseError::Unavailable);
        }
        match child
            .wait()
            .await
            .map_err(|_| ParseError::Unavailable)?
            .code()
        {
            Some(0) => serde_json::from_slice(&encoded).map_err(|_| ParseError::Unavailable),
            Some(2) => Err(ParseError::Invalid),
            _ => Err(ParseError::Unavailable),
        }
    }

    pub fn without_anchors(executable: &Path) -> Self {
        Self {
            executable: executable.to_owned(),
            anchors: None,
        }
    }
}
