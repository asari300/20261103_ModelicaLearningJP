fn exchange(ta: f64, tb: f64, h: f64, area: f64) -> Result<(f64, f64), &'static str> {
    if ![ta,tb,h,area].iter().all(|x| x.is_finite()) || h < 0.0 || area < 0.0 { return Err("invalid boundary"); }
    let q = h * area * (ta - tb);
    Ok((-q,q))
}
fn main() { let (a,b) = exchange(310.0,300.0,5.0,2.0).unwrap(); println!("q_a={a} W q_b={b} W sum={} W",a+b); }
#[cfg(test)] mod tests { use super::*; #[test] fn conserved() { assert_eq!(exchange(310.0,300.0,5.0,2.0),Ok((-100.0,100.0))); } #[test] fn invalid() { assert!(exchange(f64::NAN, 1.0, 1.0, 1.0).is_err()); } }
