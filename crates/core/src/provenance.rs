use c2pa::{Context, Error, Reader, Settings, ValidationState};
use image::ImageFormat;
use serde::{Deserialize, Serialize};
use std::io::Cursor;

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Provenance {
    NotPresent,
    Indeterminate,
    Invalid,
    Valid,
    Trusted,
}

pub(crate) fn verify(bytes: &[u8], format: ImageFormat, trust_anchors: Option<&str>) -> Provenance {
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
    let Ok(context) = settings.and_then(|settings| Context::new().with_settings(settings)) else {
        return Provenance::Indeterminate;
    };
    verify_with_context(bytes, format, context)
}

fn validation_settings() -> c2pa::Result<Settings> {
    Settings::default()
        .with_value("verify.remote_manifest_fetch", false)?
        .with_value("verify.ocsp_fetch", false)?
        .with_value("verify.ocsp_fetch_should_override", false)
}

fn verify_with_context(bytes: &[u8], format: ImageFormat, context: Context) -> Provenance {
    let format = match format {
        ImageFormat::Jpeg => "image/jpeg",
        ImageFormat::Png => "image/png",
        _ => return Provenance::Indeterminate,
    };
    match Reader::from_context(context).with_stream(format, Cursor::new(bytes)) {
        Ok(reader) => {
            if reader.active_manifest().is_none()
                || reader
                    .validation_results()
                    .and_then(|results| results.active_manifest())
                    .is_none()
            {
                return Provenance::Indeterminate;
            }
            match reader.validation_state() {
                ValidationState::Invalid => Provenance::Invalid,
                ValidationState::Valid => Provenance::Valid,
                ValidationState::Trusted => Provenance::Trusted,
            }
        }
        Err(Error::JumbfNotFound | Error::ProvenanceMissing) => Provenance::NotPresent,
        Err(
            Error::ClaimVerification(_)
            | Error::InvalidClaim(_)
            | Error::HashMismatch(_)
            | Error::CoseSignature,
        ) => Provenance::Invalid,
        Err(_) => Provenance::Indeterminate,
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
    fn distinguishes_missing_valid_trusted_tampered_and_remote_claims() {
        let asset = super::super::tests::jpeg_fixture();
        assert_eq!(
            verify(&asset, ImageFormat::Jpeg, None),
            Provenance::NotPresent
        );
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
            verify(signed.get_ref(), ImageFormat::Jpeg, None),
            Provenance::Valid
        );
        assert_eq!(
            verify_with_context(signed.get_ref(), ImageFormat::Jpeg, context),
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
            verify(&bad_signature, ImageFormat::Jpeg, None),
            Provenance::Invalid
        );

        let mut tampered = signed.into_inner();
        tampered.splice(2..2, [0xff, 0xfe, 0, 3, b'x']);
        assert_eq!(
            verify(&tampered, ImageFormat::Jpeg, None),
            Provenance::Invalid
        );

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
        assert_eq!(
            verify(external.get_ref(), ImageFormat::Jpeg, None),
            Provenance::Indeterminate
        );
    }
}
