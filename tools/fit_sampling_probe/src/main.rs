//! Experimental raw Bezier fit for the same physical polyline at varied sampling.
//! Input: id|x,y;x,y;...  Output: id|curve_count|x,y;x,y;x,y;x,y
use flo_curves::{bezier, BezierCurve, BezierCurveFactory};
use std::io::{self, BufRead};
use visioncortex::PointF64;

fn parse_point(value: &str) -> Result<PointF64, String> {
    let (x, y) = value.split_once(',').ok_or("missing point separator")?;
    Ok(PointF64 {
        x: x.parse().map_err(|_| "invalid x")?,
        y: y.parse().map_err(|_| "invalid y")?,
    })
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    for line in io::stdin().lock().lines() {
        let line = line?;
        let (id, values) = line.split_once('|').ok_or("missing record separator")?;
        let points: Vec<PointF64> = values.split(';').map(parse_point)
            .collect::<Result<_, _>>()?;
        if points.len() < 2 {
            return Err("a fit needs at least two points".into());
        }
        // Exactly the raw fitting call used by visioncortex 0.8.10. Do not
        // apply retract_handles: that independent direction bug is out of scope.
        let curves = bezier::Curve::fit_from_points(&points, 10.0)
            .ok_or("fit returned None")?;
        if curves.is_empty() {
            return Err("fit returned no curves".into());
        }
        let text = curves.iter().map(|curve| {
            let (c1, c2) = curve.control_points();
            [curve.start_point(), c1, c2, curve.end_point()].iter()
                .map(|p| format!("{:.17},{:.17}", p.x, p.y))
                .collect::<Vec<_>>().join(";")
        }).collect::<Vec<_>>().join("/");
        println!("{id}|{}|{text}", curves.len());
    }
    Ok(())
}
