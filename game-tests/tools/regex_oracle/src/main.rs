use serde_json::{json, Value};
// [{"p":..,"s":..}] in a file; a line of JSON for each
fn main() {
    let v: Value = serde_json::from_str(&std::fs::read_to_string(std::env::args().nth(1).unwrap()).unwrap()).unwrap();
    for c in v.as_array().unwrap() {
        let s = c["s"].as_str().unwrap();
        match regex::Regex::new(c["p"].as_str().unwrap()) {
            Err(e) => println!("{}", json!({"e": e.to_string()})),
            Ok(r) => {
                let m: Vec<Value> = r.captures_iter(s).map(|k| {
                    let a = k.get(0).unwrap();
                    let mut l = vec![json!(a.start()), json!(a.end())];
                    l.extend((1..k.len()).map(|i| json!(k.get(i).map_or("", |x| x.as_str()))));
                    Value::Array(l)
                }).collect();
                println!("{}", json!({"m": m, "r": r.replace_all(s, "<$0>"), "parts": r.split(s).collect::<Vec<_>>()}));
            }
        }
    }
}
