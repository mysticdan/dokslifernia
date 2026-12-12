use c2pa::{validation_results::StatusCodes, validation_status::ValidationStatus};
use c2pa::{Context, Error, Reader, Settings, ValidationState};
use image::ImageFormat;
use serde::{Deserialize, Serialize};
use std::{io::Cursor, time::SystemTime};

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Provenance {
    NotPresent,
    Indeterminate,
    Invalid,
    Valid,
    Trusted,
}

const MAX_CODES: usize = 32;
const MAX_CODE_LEN: usize = 96;

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ValidationDetails {
    pub sdk_version: String,
    pub verified_at_unix_seconds: Option<u64>,
    pub trust_policy: String,
    pub codes: Vec<ValidationCode>,
    pub truncated: bool,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct ValidationCode {
    pub scope: ValidationScope,
    pub kind: ValidationKind,
    pub code: String,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum ValidationScope {
    Reader,
    ActiveManifest,
    Ingredient,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum ValidationKind {
    Failure,
    Success,
    Informational,
}

impl ValidationDetails {
    fn new(trust_anchors: Option<&str>) -> Self {
        Self {
            sdk_version: c2pa::VERSION.to_owned(),
            verified_at_unix_seconds: SystemTime::now()
                .duration_since(SystemTime::UNIX_EPOCH)
                .ok()
                .map(|d| d.as_secs()),
            trust_policy: match trust_anchors {
                None => "offline-v1:default".into(),
                Some(pem) => format!("offline-v1:sha256:{}", crate::sha256(pem.as_bytes())),
            },
            codes: Vec::new(),
            truncated: false,
        }
    }

    fn push(&mut self, scope: ValidationScope, kind: ValidationKind, code: &str) {
        if !valid_identifier(code, MAX_CODE_LEN) {
            self.truncated = true;
            return;
        }
        if self
            .codes
            .iter()
            .any(|item| item.scope == scope && item.kind == kind && item.code == code)
        {
            return;
        }
        if self.codes.len() == MAX_CODES {
            self.truncated = true;
            return;
        }
        self.codes.push(ValidationCode {
            scope,
            kind,
            code: code.into(),
        });
    }

    pub fn is_bounded(&self) -> bool {
        valid_identifier(&self.sdk_version, 64)
            && valid_identifier(&self.trust_policy, 96)
            && self.codes.len() <= MAX_CODES
            && self
                .codes
                .iter()
                .all(|item| valid_identifier(&item.code, MAX_CODE_LEN))
    }
}

fn valid_identifier(value: &str, max: usize) -> bool {
    !value.is_empty()
        && value.len() <= max
        && value
            .bytes()
            .all(|c| c.is_ascii_alphanumeric() || b".-_:".contains(&c))
}

pub(crate) fn verify(
    bytes: &[u8],
    format: ImageFormat,
    trust_anchors: Option<&str>,
) -> (Provenance, ValidationDetails) {
    let mut details = ValidationDetails::new(trust_anchors);
    let settings = validation_settings().and_then(|settings| match trust_anchors {
        None => Ok(settings),
        Some(pem) => settings.with_value(
            "trust.anchors",
            serde_json::json!([{
                "trust_anchors": pem,
                "trust_kind": "manifest",
            }]),
        ),
    });
    let status = match settings.and_then(|settings| Context::new().with_settings(settings)) {
        Ok(context) => verify_with_context(bytes, format, context, &mut details),
        Err(_) => reader_error(
            &mut details,
            "trust_policy_configuration",
            Provenance::Indeterminate,
        ),
    };
    (status, details)
}

fn validation_settings() -> c2pa::Result<Settings> {
    Settings::default()
        .with_value("verify.remote_manifest_fetch", false)?
        .with_value("verify.ocsp_fetch", false)?
        .with_value("verify.ocsp_fetch_should_override", false)
}

fn reader_error(details: &mut ValidationDetails, code: &str, status: Provenance) -> Provenance {
    let kind = if status == Provenance::NotPresent {
        ValidationKind::Informational
    } else {
        ValidationKind::Failure
    };
    details.push(ValidationScope::Reader, kind, code);
    status
}

fn verify_with_context(
    bytes: &[u8],
    format: ImageFormat,
    context: Context,
    details: &mut ValidationDetails,
) -> Provenance {
    let format = match format {
        ImageFormat::Jpeg => "image/jpeg",
        ImageFormat::Png => "image/png",
        _ => return reader_error(details, "unsupported_format", Provenance::Indeterminate),
    };
    match Reader::from_context(context).with_stream(format, Cursor::new(bytes)) {
        Ok(reader) => {
            let Some(results) = reader.validation_results() else {
                return reader_error(
                    details,
                    "missing_validation_results",
                    Provenance::Indeterminate,
                );
            };
            let Some(active) = results
                .active_manifest()
                .filter(|_| reader.active_manifest().is_some())
            else {
                return reader_error(
                    details,
                    "missing_active_manifest",
                    Provenance::Indeterminate,
                );
            };
            let ingredients = results
                .ingredient_deltas()
                .map(Vec::as_slice)
                .unwrap_or_default();
            // Preserve room for failures before recording success or informational codes.
            for (kind, select) in [
                (
                    ValidationKind::Failure,
                    StatusCodes::failure as fn(&StatusCodes) -> &Vec<ValidationStatus>,
                ),
                (ValidationKind::Success, StatusCodes::success),
                (ValidationKind::Informational, StatusCodes::informational),
            ] {
                for code in select(active) {
                    details.push(ValidationScope::ActiveManifest, kind, code.code());
                }
                for ingredient in ingredients {
                    for code in select(ingredient.validation_deltas()) {
                        details.push(ValidationScope::Ingredient, kind, code.code());
                    }
                }
            }
            match reader.validation_state() {
                ValidationState::Invalid => Provenance::Invalid,
                ValidationState::Valid => Provenance::Valid,
                ValidationState::Trusted => Provenance::Trusted,
            }
        }
        Err(error) => {
            // Use fixed codes for Reader errors. Dynamic SDK errors can contain asset data or URLs.
            let (code, status) = match error {
                Error::JumbfNotFound | Error::ProvenanceMissing => {
                    ("manifest_not_found", Provenance::NotPresent)
                }
                Error::RemoteManifestUrl(_) | Error::RemoteManifestFetch(_) => {
                    ("remote_manifest_unavailable", Provenance::Indeterminate)
                }
                Error::ClaimVerification(_) => ("claim_verification_failed", Provenance::Invalid),
                Error::InvalidClaim(_) | Error::JumbfParseError(_) => {
                    ("malformed_manifest", Provenance::Invalid)
                }
                Error::HashMismatch(_) => ("asset_hash_mismatch", Provenance::Invalid),
                Error::CoseSignature => ("cose_signature_invalid", Provenance::Invalid),
                _ => ("reader_error", Provenance::Indeterminate),
            };
            reader_error(details, code, status)
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use base64::{engine::general_purpose::STANDARD, Engine};
    use c2pa::{Builder, EphemeralSigner, Signer, SigningAlg};
    use std::sync::Mutex;

    struct RecordingSigner {
        signer: EphemeralSigner,
        signature: Mutex<Vec<u8>>,
    }

    impl Signer for RecordingSigner {
        fn sign(&self, bytes: &[u8]) -> c2pa::Result<Vec<u8>> {
            let signature = self.signer.sign(bytes)?;
            self.signature.lock().unwrap().clone_from(&signature);
            Ok(signature)
        }

        fn alg(&self) -> SigningAlg {
            self.signer.alg()
        }

        fn certs(&self) -> c2pa::Result<Vec<Vec<u8>>> {
            self.signer.certs()
        }

        fn reserve_size(&self) -> usize {
            self.signer.reserve_size()
        }
    }

    #[test]
    fn details_bound_and_identify_policy_without_copying_claims() {
        let mut details = ValidationDetails::new(Some("anchors"));
        assert_eq!(
            details.trust_policy,
            format!("offline-v1:sha256:{}", crate::sha256(b"anchors"))
        );
        for i in 0..64 {
            details.push(
                ValidationScope::ActiveManifest,
                ValidationKind::Failure,
                &format!("test.{i}"),
            );
        }
        details.push(
            ValidationScope::Reader,
            ValidationKind::Failure,
            "https://example.invalid/private",
        );
        assert_eq!(details.codes.len(), MAX_CODES);
        assert!(details.truncated);
        assert!(details.is_bounded());
    }

    #[test]
    fn distinguishes_missing_valid_trusted_tampered_and_remote_claims() {
        let asset = super::super::tests::jpeg_fixture();
        let (status, details) = verify(&asset, ImageFormat::Jpeg, None);
        assert_eq!(status, Provenance::NotPresent);
        assert_eq!(details.sdk_version, c2pa::VERSION);
        assert_eq!(details.trust_policy, "offline-v1:default");
        assert!(details.verified_at_unix_seconds.is_some());
        assert_eq!(details.codes[0].code, "manifest_not_found");
        let signer = RecordingSigner {
            signer: EphemeralSigner::new("dokslifernia-test.local").unwrap(),
            signature: Mutex::new(Vec::new()),
        };
        let leaf_der = &signer.certs().unwrap()[0];
        let pem = format!(
            "-----BEGIN CERTIFICATE-----\n{}\n-----END CERTIFICATE-----\n",
            STANDARD.encode(leaf_der)
        );
        let settings = validation_settings()
            .unwrap()
            .with_value(
                "trust.anchors",
                serde_json::json!([{ "trust_anchors": "", "trust_kind": "manifest", "allowed_list": pem }]),
            )
            .unwrap();
        let context = Context::new().with_settings(settings).unwrap();
        let mut builder = Builder::from_context(Context::new())
            .with_definition(r#"{"claim_version":1,"title":"Synthetic JPEG fixture"}"#)
            .unwrap();
        let mut signed = Cursor::new(Vec::new());
        builder
            .sign(&signer, "image/jpeg", &mut Cursor::new(&asset), &mut signed)
            .unwrap();
        assert_eq!(
            verify(signed.get_ref(), ImageFormat::Jpeg, None).0,
            Provenance::Valid
        );
        assert_eq!(
            verify_with_context(
                signed.get_ref(),
                ImageFormat::Jpeg,
                context,
                &mut ValidationDetails::new(None)
            ),
            Provenance::Trusted
        );
        let mut bad_signature = signed.get_ref().clone();
        {
            let signature = signer.signature.lock().unwrap();
            let offset = bad_signature
                .windows(signature.len())
                .position(|window| window == signature.as_slice())
                .expect("embedded COSE signature");
            bad_signature[offset] ^= 1;
        }
        assert_eq!(
            verify(&bad_signature, ImageFormat::Jpeg, None).0,
            Provenance::Invalid
        );

        let mut tampered = signed.into_inner();
        tampered.splice(2..2, [0xff, 0xfe, 0, 3, b'x']);
        let (status, details) = verify(&tampered, ImageFormat::Jpeg, None);
        assert_eq!(status, Provenance::Invalid);
        assert!(details
            .codes
            .iter()
            .any(|status| status.kind == ValidationKind::Failure
                && status.code.to_lowercase().contains("mismatch")));

        let mut external = Cursor::new(Vec::new());
        builder
            .set_no_embed(true)
            .set_remote_url("https://example.invalid/manifest.c2pa")
            .sign(
                &signer,
                "image/jpeg",
                &mut Cursor::new(&asset),
                &mut external,
            )
            .unwrap();
        let (status, details) = verify(external.get_ref(), ImageFormat::Jpeg, None);
        assert_eq!(status, Provenance::Indeterminate);
        assert!(details
            .codes
            .iter()
            .any(|code| code.code == "remote_manifest_unavailable"));
    }
}
