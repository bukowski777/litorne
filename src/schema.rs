use crate::tools::Check;
use serde_json::Value;

const MAX_DEPTH: usize = 16;
const MAX_ALTERNATIVES: usize = 32;
const MAX_WORK: usize = 4096;
const LIMIT_ERROR: &str = "Tool schema validation limit exceeded.";

fn schema_type(value: &Value) -> bool {
    let known = |name: &str| {
        matches!(
            name,
            "string" | "integer" | "number" | "boolean" | "object" | "array" | "null"
        )
    };
    match value {
        Value::String(name) => known(name),
        Value::Array(names) => {
            (1..=7).contains(&names.len())
                && names.iter().all(|name| name.as_str().is_some_and(known))
        }
        _ => false,
    }
}

fn pointer_segment(segment: &str) -> Option<String> {
    let mut decoded = String::with_capacity(segment.len());
    let mut chars = segment.chars();
    while let Some(c) = chars.next() {
        if c != '~' {
            decoded.push(c);
            continue;
        }
        decoded.push(match chars.next()? {
            '0' => '~',
            '1' => '/',
            _ => return None,
        });
    }
    Some(decoded)
}

fn resolve_local<'a>(root: &'a Value, reference: &str) -> Option<&'a Value> {
    let raw = reference.strip_prefix("#/$defs/")?;
    if raw.contains(['/', '%']) {
        return None;
    }
    root["$defs"].get(pointer_segment(raw)?)
}

// Only accept keywords whose constraints we check. Never load external schemas.
pub fn supported(s: &Value, depth: usize) -> bool {
    let mut work = MAX_WORK;
    supported_at(s, s, depth, &mut Vec::new(), &mut work)
}

fn supported_at(
    root: &Value,
    s: &Value,
    depth: usize,
    refs: &mut Vec<String>,
    work: &mut usize,
) -> bool {
    if depth > MAX_DEPTH || *work == 0 {
        return false;
    }
    *work -= 1;
    if s.is_boolean() {
        return true;
    }
    let Some(obj) = s.as_object() else {
        return false;
    };
    obj.iter().all(|(k, v)| match k.as_str() {
        "$schema" | "title" | "description" => v.is_string(),
        "type" => schema_type(v),
        "const" | "default" => true,
        "examples" => v.is_array(),
        "required" => v.as_array().is_some_and(|items| {
            items.len() <= 256
                && items.iter().all(Value::is_string)
                && items
                    .iter()
                    .enumerate()
                    .all(|(i, item)| !items[..i].contains(item))
        }),
        "enum" => v
            .as_array()
            .is_some_and(|items| (1..=4096).contains(&items.len())),
        "$defs" => v.as_object().is_some_and(|definitions| {
            definitions
                .values()
                .all(|schema| supported_at(root, schema, depth + 1, refs, work))
        }),
        "$ref" => v.as_str().is_some_and(|reference| {
            if refs.iter().any(|seen| seen == reference) {
                return false;
            }
            let Some(target) = resolve_local(root, reference) else {
                return false;
            };
            refs.push(reference.to_owned());
            let ok = supported_at(root, target, depth + 1, refs, work);
            refs.pop();
            ok
        }),
        "anyOf" | "oneOf" | "allOf" => v.as_array().is_some_and(|alternatives| {
            !alternatives.is_empty()
                && alternatives.len() <= MAX_ALTERNATIVES
                && alternatives
                    .iter()
                    .all(|schema| supported_at(root, schema, depth + 1, refs, work))
        }),
        "properties" => v.as_object().is_some_and(|p| {
            p.values()
                .all(|sub| supported_at(root, sub, depth + 1, refs, work))
        }),
        "additionalProperties" | "items" => supported_at(root, v, depth + 1, refs, work),
        "minimum" | "maximum" => v.is_number(),
        "minLength" | "maxLength" | "minItems" | "maxItems" => v.is_u64(),
        _ => false,
    })
}

// Preserve the full signed and unsigned JSON integer range. An f64
// comparison alone can make distinct integers above 2^53 look equal.
fn below(left: &Value, right: &Value) -> bool {
    let integer = |n: &Value| {
        n.as_i64()
            .map(i128::from)
            .or_else(|| n.as_u64().map(i128::from))
    };
    match (integer(left), integer(right)) {
        (Some(a), Some(b)) => a < b,
        // The integer operand fits i64 or u64. For a float beyond
        // i128, saturating the conversion still preserves ordering.
        (Some(a), None) => right.as_f64().is_some_and(|b| a < b.ceil() as i128),
        (None, Some(b)) => left.as_f64().is_some_and(|a| (a.floor() as i128) < b),
        _ => left
            .as_f64()
            .zip(right.as_f64())
            .is_some_and(|(a, b)| a < b),
    }
}

fn equal(left: &Value, right: &Value) -> bool {
    match (left, right) {
        (Value::Number(_), Value::Number(_)) => !below(left, right) && !below(right, left),
        (Value::Array(a), Value::Array(b)) => {
            a.len() == b.len() && a.iter().zip(b).all(|(x, y)| equal(x, y))
        }
        (Value::Object(a), Value::Object(b)) => {
            a.len() == b.len()
                && a.iter()
                    .all(|(key, x)| b.get(key).is_some_and(|y| equal(x, y)))
        }
        _ => left == right,
    }
}

fn size_ok(schema: &Value, size: usize, min: &str, max: &str) -> bool {
    let n = size as u64;
    schema[min].as_u64().is_none_or(|v| n >= v) && schema[max].as_u64().is_none_or(|v| n <= v)
}

// The client still owns the final security decision and any custom grammar checks.
pub fn validate(schema: &Value, value: &Value, depth: usize) -> Check<()> {
    let mut work = MAX_WORK;
    validate_at(schema, schema, value, depth, &mut Vec::new(), &mut work)
}

fn validate_at(
    root: &Value,
    schema: &Value,
    value: &Value,
    depth: usize,
    refs: &mut Vec<String>,
    work: &mut usize,
) -> Check<()> {
    if *work == 0 {
        return Err(LIMIT_ERROR);
    }
    *work -= 1;
    if depth > MAX_DEPTH || schema == false {
        return Err("An argument is not allowed by the tool schema.");
    }
    if schema == true {
        return Ok(());
    }
    if let Some(reference) = schema["$ref"].as_str() {
        if refs.iter().any(|seen| seen == reference) {
            return Err("A cyclic tool schema reference is not allowed.");
        }
        let target =
            resolve_local(root, reference).ok_or("Invalid local tool schema reference.")?;
        refs.push(reference.to_owned());
        let result = validate_at(root, target, value, depth + 1, refs, work);
        refs.pop();
        result?;
    }
    if let Some(all) = schema["allOf"].as_array() {
        for candidate in all {
            validate_at(root, candidate, value, depth + 1, refs, work)?;
        }
    }
    if let Some(any) = schema["anyOf"].as_array() {
        let mut matched = false;
        for candidate in any {
            match validate_at(root, candidate, value, depth + 1, refs, work) {
                Ok(()) => {
                    matched = true;
                    break;
                }
                Err(LIMIT_ERROR) => return Err(LIMIT_ERROR),
                Err(_) => (),
            }
        }
        if !matched {
            return Err("No matching argument schema.");
        }
    }
    if let Some(one) = schema["oneOf"].as_array() {
        let mut matches = 0;
        for candidate in one {
            match validate_at(root, candidate, value, depth + 1, refs, work) {
                Ok(()) => matches += 1,
                Err(LIMIT_ERROR) => return Err(LIMIT_ERROR),
                Err(_) => (),
            }
        }
        if matches != 1 {
            return Err("Expected exactly one matching argument schema.");
        }
    }
    let matches_type = |ty: &str| match ty {
        "string" => value.is_string(),
        "integer" => value.as_f64().is_some_and(|n| n.fract() == 0.0),
        "number" => value.is_number(),
        "boolean" => value.is_boolean(),
        "object" => value.is_object(),
        "array" => value.is_array(),
        "null" => value.is_null(),
        _ => false,
    };
    let typed = match schema.get("type") {
        None => true,
        Some(Value::String(t)) => matches_type(t),
        Some(Value::Array(types)) => types.iter().any(|t| t.as_str().is_some_and(matches_type)),
        _ => false,
    };
    if !typed {
        return Err(match schema["type"].as_str() {
            Some("integer") => "Expected an integer argument.",
            Some("string") => "Expected a string argument.",
            Some("number") => "Expected a numeric argument.",
            Some("boolean") => "Expected a boolean argument.",
            Some("object") => "Expected a JSON object for arguments.",
            Some("array") => "Expected an array argument.",
            _ => "Wrong argument type for the tool schema.",
        });
    }
    if schema.get("const").is_some_and(|c| !equal(c, value))
        || schema["enum"]
            .as_array()
            .is_some_and(|a| !a.iter().any(|c| equal(c, value)))
    {
        return Err("An argument is outside the allowed set of values.");
    }
    if below(value, &schema["minimum"]) || below(&schema["maximum"], value) {
        return Err("A numeric argument is outside its allowed range.");
    }
    if let Some(t) = value.as_str()
        && !size_ok(schema, t.chars().count(), "minLength", "maxLength")
    {
        return Err("A string argument is outside its allowed length.");
    }
    if let Some(obj) = value.as_object() {
        let props = &schema["properties"];
        if let Some(required) = schema["required"].as_array()
            && !required
                .iter()
                .all(|k| k.as_str().is_some_and(|k| obj.contains_key(k)))
        {
            return Err("A required tool argument is missing.");
        }
        return obj.iter().try_for_each(|(k, v)| {
            if let Some(sub) = props.get(k) {
                validate_at(root, sub, v, depth + 1, refs, work)
            } else if let Some(additional) = schema.get("additionalProperties") {
                validate_at(root, additional, v, depth + 1, refs, work)
            } else {
                Ok(())
            }
        });
    }
    if let Some(items) = value.as_array() {
        if !size_ok(schema, items.len(), "minItems", "maxItems") {
            return Err("An array argument has the wrong number of items.");
        }
        if let Some(item_schema) = schema.get("items") {
            return items
                .iter()
                .try_for_each(|v| validate_at(root, item_schema, v, depth + 1, refs, work));
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::{supported, validate};
    use serde_json::json;

    #[test]
    fn combinators_apply_their_json_schema_semantics() {
        let schema = json!({
            "allOf": [
                {"type":"integer", "minimum":1},
                {"anyOf":[{"maximum":3}, {"const":8}]}
            ]
        });
        assert!(supported(&schema, 0));
        for accepted in [json!(1), json!(3), json!(8)] {
            assert!(validate(&schema, &accepted, 0).is_ok(), "{accepted}");
        }
        for rejected in [json!(0), json!(4), json!("1")] {
            assert!(validate(&schema, &rejected, 0).is_err(), "{rejected}");
        }

        let one = json!({"oneOf":[{"type":"number"}, {"type":"integer"}]});
        assert!(validate(&one, &json!(1.5), 0).is_ok());
        assert!(validate(&one, &json!(1), 0).is_err());
    }

    #[test]
    fn local_references_resolve_inside_defs() {
        let schema = json!({
            "$defs": {
                "positive": {"type":"integer", "minimum":1},
                "entry": {
                    "type":"object",
                    "properties":{"count":{"$ref":"#/$defs/positive"}},
                    "required":["count"],
                    "additionalProperties":false
                }
            },
            "$ref":"#/$defs/entry"
        });
        assert!(supported(&schema, 0));
        assert!(validate(&schema, &json!({"count":2}), 0).is_ok());
        assert!(validate(&schema, &json!({"count":0}), 0).is_err());
        assert!(validate(&schema, &json!({"count":2,"extra":true}), 0).is_err());
    }

    #[test]
    fn unsupported_or_excessive_schemas_are_rejected() {
        for schema in [
            json!({"$ref":"https://example.invalid/schema"}),
            json!({"$ref":"file:///private/schema"}),
            json!({"$ref":"#/$defs/missing", "$defs":{}}),
            json!({"$ref":"#/$defs/loop", "$defs":{"loop":{"$ref":"#/$defs/loop"}}}),
            json!({"type":"string", "pattern":".*"}),
            json!({"anyOf":[]}),
            json!({"oneOf":vec![json!(true); 33]}),
            json!({"type":"mystery"}),
            json!({"$ref":"#/examples/0","examples":[true]}),
            json!({"type":"array","enum":vec![1;4097]}),
        ] {
            assert!(!supported(&schema, 0), "{schema}");
        }
    }

    #[test]
    fn ordinary_object_and_array_defaults_remain_compatible() {
        let object = json!({"type":"object", "properties":{"known":{"type":"boolean"}}});
        assert!(validate(&object, &json!({"unknown":"kept"}), 0).is_ok());
        let array = json!({"type":"array"});
        assert!(validate(&array, &json!([1, "two", null]), 0).is_ok());
        let nullable = json!({"type":["string","null"], "minLength":2});
        assert!(supported(&nullable, 0));
        assert!(validate(&nullable, &json!(null), 0).is_ok());
        assert!(validate(&nullable, &json!("x"), 0).is_err());
    }

    #[test]
    fn traversal_budget_covers_references_branches_and_array_items() {
        let references = || vec![json!({"$ref":"#/$defs/leaf"}); 32];
        let schema = json!({
            "$defs": {
                "leaf": true,
                "first": {"allOf": references()},
                "second": {"allOf": vec![json!({"$ref":"#/$defs/first"}); 32]}
            },
            "$ref":"#/$defs/second"
        });
        assert!(!supported(&schema, 0));

        let array = json!({"type":"array", "items":true});
        assert!(validate(&array, &json!(vec![0; 4096]), 0).is_err());
    }

    #[test]
    fn reference_shaped_annotation_values_are_opaque() {
        let schema = json!({
            "type":"string",
            "default":{"$ref":"https://example.invalid/default"},
            "examples":[{"$ref":"file:///private/example"}],
            "description":"The literal text $ref is documentation."
        });
        assert!(supported(&schema, 0));
        assert!(validate(&schema, &json!("value"), 0).is_ok());
    }

    #[test]
    fn integer_limits_are_exact_above_float_precision() {
        let limit = json!({"maximum":9007199254740992_u64});
        assert!(validate(&limit, &json!(9007199254740993_u64), 0).is_err());
        let limit = json!({"maximum":9007199254740992.0});
        assert!(validate(&limit, &json!(9007199254740993_u64), 0).is_err());
        let limit = json!({"type":"integer"});
        assert!(validate(&limit, &json!(1.0), 0).is_ok());
        assert!(validate(&limit, &json!(1.5), 0).is_err());
        let limit = json!({"minimum":-9007199254740992_i64});
        assert!(validate(&limit, &json!(-9007199254740993_i64), 0).is_err());
    }

    #[test]
    fn enum_and_const_compare_numbers_by_value() {
        let s = json!({"const":{"x":[1]},"enum":[{"x":[1]}]});
        assert!(validate(&s, &json!({"x":[1.0]}), 0).is_ok());
        assert!(validate(&s, &json!({"x":[1.5]}), 0).is_err());
        let s = json!({"enum":[9007199254740992.0]});
        assert!(validate(&s, &json!(9007199254740993_u64), 0).is_err());
    }
}
