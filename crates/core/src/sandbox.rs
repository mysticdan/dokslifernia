use crate::{Evidence, MAX_BYTES};
use std::{
    path::{Path, PathBuf},
    process::Stdio,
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
            self.command()
                .arg("--self-check")
                .stdin(Stdio::null())
                .stdout(Stdio::null())
                .status(),
        )
        .await??;
        anyhow::ensure!(status.success(), "parser security self-check failed");
        Ok(())
    }

    fn command(&self) -> Command {
        let mut cmd = Command::new(&self.executable);
        cmd.env_clear().kill_on_drop(true).stderr(Stdio::null());
        #[cfg(target_os = "linux")]
        {
            let parent = std::process::id() as libc::pid_t;
            // This runs after fork and before exec. The child uses only
            // syscalls and constructs errors without allocation or locks.
            unsafe {
                cmd.pre_exec(move || {
                    if libc::prctl(
                        libc::PR_SET_PDEATHSIG,
                        libc::SIGKILL as libc::c_ulong,
                        0 as libc::c_ulong,
                        0 as libc::c_ulong,
                        0 as libc::c_ulong,
                    ) != 0
                    {
                        return Err(std::io::Error::last_os_error());
                    }
                    // Close the race where the launching process died before
                    // the kernel registered the parent-death signal.
                    if libc::getppid() != parent {
                        return Err(std::io::Error::from_raw_os_error(libc::ESRCH));
                    }
                    Ok(())
                });
            }
        }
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
            Some(0) => decode_bound_evidence(&encoded, bytes),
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

fn decode_bound_evidence(encoded: &[u8], bytes: &[u8]) -> Result<Evidence, ParseError> {
    let evidence: Evidence =
        serde_json::from_slice(encoded).map_err(|_| ParseError::Unavailable)?;
    // Bind the report to the bytes observed by the parent, outside the decoder.
    let observed_digest = crate::sha256(bytes);
    if evidence.sha256 != observed_digest
        || evidence
            .provenance_details
            .as_ref()
            .is_some_and(|details| !details.is_bounded())
    {
        return Err(ParseError::Unavailable);
    }
    Ok(evidence)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{inspect, sha256};
    use image::{DynamicImage, ImageFormat};
    use std::io::Cursor;

    #[test]
    fn rejects_parser_output_bound_to_different_input() {
        let mut image = Cursor::new(Vec::new());
        DynamicImage::new_rgb8(16, 16)
            .write_to(&mut image, ImageFormat::Png)
            .unwrap();
        let bytes = image.get_ref();
        let mut evidence = inspect(bytes).unwrap();
        assert_eq!(
            decode_bound_evidence(&serde_json::to_vec(&evidence).unwrap(), bytes)
                .unwrap()
                .sha256,
            sha256(bytes)
        );
        evidence.sha256 = sha256(b"different input");
        assert_eq!(
            decode_bound_evidence(&serde_json::to_vec(&evidence).unwrap(), bytes).unwrap_err(),
            ParseError::Unavailable
        );
    }
}
