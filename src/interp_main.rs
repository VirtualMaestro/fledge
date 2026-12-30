//! `fledge-interp`: what `fledge run --interpret FILE` runs. See src/lite.rs.
fn main() {
    fledge::quiet_output();
    fledge::lite::main()
}
