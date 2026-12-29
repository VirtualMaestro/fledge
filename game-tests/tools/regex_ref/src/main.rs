use std::io::{Read, Write};
// input: pairs of hex lines: pattern, text; output: a line for each: matches as start,end[:gs,ge..]; and the replaced text
fn unhex(s: &str) -> Vec<u8> { (0..s.len() / 2).map(|i| u8::from_str_radix(&s[2 * i..2 * i + 2], 16).unwrap()).collect() }
fn main() {
    let mut t = String::new();
    std::io::stdin().read_to_string(&mut t).unwrap();
    let l: Vec<&str> = t.split('\n').collect();
    let mut o = String::new();
    for p in l.chunks(2) {
        if p.len() < 2 { break }
        let pat = String::from_utf8(unhex(p[0])).unwrap();
        let Ok(text) = String::from_utf8(unhex(p[1])) else { o.push_str("not text\n"); continue };
        match regex::Regex::new(&pat) {
            Err(_) => o.push_str("bad\n"),
            Ok(r) => {
                for c in r.captures_iter(&text) {
                    let m = c.get(0).unwrap();
                    o.push_str(&format!("{},{}", m.start(), m.end()));
                    for i in 1..c.len() { match c.get(i) { Some(g) => o.push_str(&format!(":{}", g.as_str().bytes().map(|b| format!("{b:02x}")).collect::<String>())), None => o.push(':') } }
                    o.push(' ');
                }
                let z = r.split(&text).map(|x| x.bytes().map(|b| format!("{b:02x}")).collect::<String>()).collect::<Vec<_>>().join("|");
                let q = r.replace_all(&text, "<$0>");
                o.push_str(&format!("/{z}/{}\n", q.bytes().map(|b| format!("{b:02x}")).collect::<String>()));
            }
        }
    }
    std::io::stdout().write_all(o.as_bytes()).unwrap();
}
