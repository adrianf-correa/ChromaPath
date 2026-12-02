//! Read-only observer of the cached original flo_curves 0.3.1 fit helpers.
//! No fitting implementation is replaced. Overrides are diagnostic interventions.
use std::io::{self, BufRead};
use visioncortex::PointF64;

mod geo { pub use flo_curves::geo::*; }
mod observed {
    pub mod curve { pub use flo_curves::bezier::*; }
    pub mod basis { pub use flo_curves::bezier::*; }
    pub mod fit {
        include!("../../../outputs/backend-investigation/cargo-home/registry/src/index.crates.io-1949cf8c6b5b557f/flo_curves-0.3.1/src/bezier/fit.rs");

        pub fn observe(id: &str, points: &[visioncortex::PointF64], tangent: Option<Vec<visioncortex::PointF64>>, parameters: Option<Vec<f64>>) {
            let frozen = tangent.is_some() || parameters.is_some();
            let start = tangent.as_ref().map(|x| x[0]).unwrap_or_else(|| start_tangent(points));
            let end = tangent.as_ref().map(|x| x[1]).unwrap_or_else(|| end_tangent(points));
            let chords = parameters.unwrap_or_else(|| chords_for_points(points));
            assert_eq!(chords.len(), points.len());
            let mut c = [[0.0; 2]; 2];
            let mut x = [0.0; 2];
            let mut contributions = Vec::new();
            let last = points[points.len()-1];
            // Observe normal-equation terms; solution comes from original helper.
            for (&p, &t) in points.iter().zip(chords.iter()) {
                let v = 1.0-t;
                let (b0,b1,b2,b3) = (v*v*v,3.0*t*v*v,3.0*t*t*v,t*t*t);
                let a = (start*b1, end*b2);
                let residual = p-(points[0]*b0+points[0]*b1+last*b2+last*b3);
                let terms = [Coordinate::dot(&a.0,&a.0),Coordinate::dot(&a.0,&a.1),Coordinate::dot(&a.1,&a.1),Coordinate::dot(&a.0,&residual),Coordinate::dot(&a.1,&residual)];
                c[0][0] += terms[0]; c[0][1] += terms[1]; c[1][0] = c[0][1]; c[1][1] += terms[2];
                x[0] += terms[3]; x[1] += terms[4];
                contributions.push(terms);
            }
            let determinant = c[0][0]*c[1][1]-c[1][0]*c[0][1];
            let alpha = if determinant.abs()<1.0e-4 { [0.0,0.0] } else {
                [(x[0]*c[1][1]-x[1]*c[0][1])/determinant,
                 (c[0][0]*x[1]-c[1][0]*x[0])/determinant]
            };
            let epsilon = 1.0e-6*Coordinate::distance_to(&points[0],&last);
            let fallback = alpha.iter().any(|&v| v<epsilon);
            let initial: Curve<visioncortex::PointF64> = generate_bezier(points,&chords,&start,&end);
            let (error, worst) = max_error_for_curve(points,&chords,&initial);
            let (c1,c2) = initial.control_points();
            let controls = [initial.start_point(),c1,c2,initial.end_point()].map(|p| [p.x,p.y]);
            // A frozen intervention must never run automatic tangent/chord
            // estimation, reparameterization or recursive splitting afterwards.
            let actual: Vec<Curve<visioncortex::PointF64>> = if frozen { Vec::new() } else { fit_curve(points,10.0).unwrap() };
            let actual_controls: Vec<_> = actual.iter().map(|q| {
                let (a,b)=q.control_points(); [q.start_point(),a,b,q.end_point()].map(|p| [p.x,p.y])
            }).collect();
            println!("{}|{{\"t\":{:?},\"tangents\":{:?},\"C\":{:?},\"X\":{:?},\"determinant\":{:?},\"alpha\":{:?},\"fallback\":{},\"point_terms\":{:?},\"initial_controls\":{:?},\"initial_error\":{:?},\"worst_index\":{},\"would_reparameterize\":{},\"would_split_after_initial\":{},\"actual_controls\":{:?},\"unconstrained_fit_skipped\":{}}}",
                id,chords,[[start.x,start.y],[end.x,end.y]],c,x,determinant,alpha,fallback,contributions,controls,error,worst,error>10.0 && error<40.0,error>10.0,actual_controls,frozen);
        }

        #[cfg(test)]
        mod tests {
            use super::*;
            #[test]
            fn included_source_matches_unmodified_dependency() {
                let points: Vec<visioncortex::PointF64> = (0..9).map(|i| {
                    let t=i as f64/8.0;
                    visioncortex::PointF64 {x:12.0*t, y:2.0*t*(1.0-t)}
                }).collect();
                let actual: Vec<Curve<visioncortex::PointF64>> = flo_curves::bezier::fit_curve(&points,10.0).unwrap();
                let included: Vec<Curve<visioncortex::PointF64>> = fit_curve(&points,10.0).unwrap();
                let initial: Curve<visioncortex::PointF64> = generate_bezier(&points,&chords_for_points(&points),&start_tangent(&points),&end_tangent(&points));
                assert_eq!(actual.len(),1);
                assert_eq!(included.len(),1);
                assert_eq!(actual[0].control_points(),included[0].control_points());
                assert_eq!(actual[0].control_points(),initial.control_points());
            }
        }
    }
}

fn parse_points(text: &str) -> Result<Vec<PointF64>, Box<dyn std::error::Error>> {
    text.split(';').map(|p| {
        let (x,y)=p.split_once(',').ok_or("missing comma")?;
        Ok(PointF64 { x:x.parse()?, y:y.parse()? })
    }).collect()
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    for line in io::stdin().lock().lines() {
        let line=line?;
        let fields: Vec<_> = line.split('|').collect();
        if fields.len()!=4 { return Err("expected id|points|tangents-or-dash|parameters-or-dash".into()); }
        let points=parse_points(fields[1])?;
        if points.len()<3 || points.len()>100 { return Err("observer requires one 3..100-point block".into()); }
        let tangents=if fields[2]=="-" { None } else { let p=parse_points(fields[2])?; if p.len()!=2 { return Err("two tangent vectors required".into()); } Some(p) };
        let parameters=if fields[3]=="-" { None } else { Some(fields[3].split(',').map(str::parse).collect::<Result<Vec<f64>,_>>()?) };
        observed::fit::observe(fields[0],&points,tangents,parameters);
    }
    Ok(())
}
