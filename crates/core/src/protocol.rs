use crate::Evidence;
use serde::{Deserialize, Serialize};

#[derive(Deserialize, Serialize)]
#[serde(
    tag = "outcome",
    content = "evidence",
    rename_all = "snake_case",
    deny_unknown_fields
)]
pub enum Outcome {
    Evidence(Evidence),
    Invalid,
    Retry,
}
