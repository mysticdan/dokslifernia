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
