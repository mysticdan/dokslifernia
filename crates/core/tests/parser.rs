#![cfg(target_os = "linux")]

use dokslifernia_core::sandbox::{ParseError, Parser};
use image::{DynamicImage, ImageFormat};
use std::{io::Cursor, path::Path};

#[tokio::test]
async fn parser_isolated_and_decodes_held_bytes() {
    let parser = Parser::without_anchors(Path::new(env!("CARGO_BIN_EXE_dokslifernia-parser")));
    parser.check().await.unwrap();
    let mut encoded = Cursor::new(Vec::new());
    DynamicImage::new_rgb8(24, 32)
        .write_to(&mut encoded, ImageFormat::Png)
        .unwrap();
    let evidence = parser.inspect(encoded.get_ref()).await.unwrap();
    assert_eq!((evidence.width, evidence.height), (24, 32));
    assert_eq!(
        parser.inspect(b"invalid data").await.unwrap_err(),
        ParseError::Invalid
    );
}

#[tokio::test]
async fn verifies_signed_jpeg_inside_sandbox() {
    use c2pa::{Builder, Context, EphemeralSigner};
    use dokslifernia_core::provenance::Provenance;

    let mut picture = Cursor::new(Vec::new());
    DynamicImage::new_rgb8(24, 32)
        .write_to(&mut picture, ImageFormat::Jpeg)
        .unwrap();
    let signer = EphemeralSigner::new("sandbox-fixture.local").unwrap();
    let mut builder = Builder::from_context(Context::new())
        .with_definition(r#"{"claim_version":1,"title":"Sandbox fixture"}"#)
        .unwrap();
    let mut signed = Cursor::new(Vec::new());
    builder
        .sign(&signer, "image/jpeg", &mut picture, &mut signed)
        .unwrap();
    let parser = Parser::without_anchors(Path::new(env!("CARGO_BIN_EXE_dokslifernia-parser")));
    assert_eq!(
        parser.inspect(signed.get_ref()).await.unwrap().provenance,
        Provenance::Valid
    );
}

#[tokio::test]
async fn rejects_truncated_images_and_oversized_input() {
    let parser = Parser::without_anchors(Path::new(env!("CARGO_BIN_EXE_dokslifernia-parser")));
    for format in [ImageFormat::Png, ImageFormat::Jpeg] {
        let mut encoded = Cursor::new(Vec::new());
        DynamicImage::new_rgb8(24, 32)
            .write_to(&mut encoded, format)
            .unwrap();
        let bytes = encoded.into_inner();
        for length in [0, 1, 2, 4, 8, 16, bytes.len() / 2] {
            assert_eq!(
                parser.inspect(&bytes[..length]).await.unwrap_err(),
                ParseError::Invalid,
                "{format:?} truncated at {length} bytes",
            );
        }
    }
    let oversized = vec![0; dokslifernia_core::MAX_BYTES + 1];
    assert_eq!(
        parser.inspect(&oversized).await.unwrap_err(),
        ParseError::Invalid
    );
}

#[tokio::test]
async fn deadline_terminates_and_reaps_the_parser_process() {
    use std::{
        fs,
        os::unix::fs::PermissionsExt,
        time::{Duration, SystemTime},
    };

    let nonce = SystemTime::now()
        .duration_since(SystemTime::UNIX_EPOCH)
        .unwrap()
        .as_nanos();
    let directory = std::env::temp_dir().join(format!(
        "dokslifernia-parser-{}-{nonce}",
        std::process::id()
    ));
    fs::create_dir(&directory).unwrap();
    let path = directory.join("parser");
    fs::write(
        &path,
        "#!/bin/sh\nprintf '%s' \"$$\" > \"$0.pid\"\nexec /bin/sleep 60\n",
    )
    .unwrap();
    fs::set_permissions(&path, fs::Permissions::from_mode(0o700)).unwrap();
    let parser = Parser::without_anchors(&path);

    assert_eq!(
        parser.inspect(b"fixture").await.unwrap_err(),
        ParseError::Unavailable
    );
    let pid: u32 = fs::read_to_string(path.with_extension("pid"))
        .unwrap()
        .parse()
        .unwrap();
    let proc = std::path::PathBuf::from(format!("/proc/{pid}"));
    let outcome = tokio::time::timeout(Duration::from_secs(2), async {
        while proc.exists() {
            tokio::time::sleep(Duration::from_millis(20)).await;
        }
    })
    .await;
    fs::remove_dir_all(directory).unwrap();
    assert!(
        outcome.is_ok(),
        "parser process was not reaped after cancellation"
    );
}
