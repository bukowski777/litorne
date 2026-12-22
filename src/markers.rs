use serde_json::Value;

const MARKERS: &[&str] = &[
    "<bos>",
    "<eos>",
    "<pad>",
    "<unk>",
    "<mask>",
    "<|tool>",
    "<tool|>",
    "<|tool_call>",
    "<tool_call|>",
    "<|tool_response>",
    "<tool_response|>",
    "<|think|>",
    "<|channel>",
    "<channel|>",
    "<|turn>",
    "<turn|>",
    "<|image>",
    "<|audio>",
    "<|image|>",
    "<|audio|>",
    "<image|>",
    "<audio|>",
    "<|video|>",
    "<|\"|>",
];

const ESCAPED: &str = "<\u{200b}";

// Only rewrite the opening '<' of an exact reserved marker. Most strings
// need no new allocation. All offsets refer to the unmodified input.
fn rewrite(text: &mut String, from: &str, to: &str) {
    let mut result = String::new();
    let mut start = 0;
    for (at, _) in text.match_indices(from) {
        let after = at + from.len();
        if MARKERS
            .iter()
            .any(|tag| text[after..].starts_with(&tag[1..]))
        {
            result.push_str(&text[start..at]);
            result.push_str(to);
            start = after;
        }
    }
    if start != 0 {
        result.push_str(&text[start..]);
        *text = result;
    }
}

pub fn escape(text: &mut String) {
    rewrite(text, "<", ESCAPED);
}

// Only model-generated payloads cross this boundary. Decode JSON first so
// literal U+200B and JSON escapes are treated identically.
pub fn restore(value: &mut Value) -> Result<(), &'static str> {
    match value {
        Value::String(s) => rewrite(s, ESCAPED, "<"),
        Value::Array(values) => values.iter_mut().try_for_each(restore)?,
        Value::Object(map) => {
            if map.keys().any(|k| k.contains(ESCAPED)) {
                for (mut key, value) in std::mem::take(map) {
                    rewrite(&mut key, ESCAPED, "<");
                    if map.insert(key, value).is_some() {
                        return Err("Duplicate argument keys after restoring Gemma markers.");
                    }
                }
            }
            map.values_mut().try_for_each(restore)?;
        }
        _ => {}
    }
    Ok(())
}
