"""Guard fixed raster arithmetic and the local vector-connectivity diagnostic."""
import unittest
import xml.etree.ElementTree as ET
import numpy as np
from tools.splice_raster_stability_audit import block_mean,mse,rankings
from tools.splice_raster_pixel_audit import paint_label,line_crossings,power,roots


def rectangle(x0,y0,x1,y1):
    points=np.array([[x0,y0],[x1,y0],[x1,y1],[x0,y1],[x0,y0]],dtype=float)
    return [np.array([a,a+(b-a)/3,a+2*(b-a)/3,b]) for a,b in zip(points,points[1:])]


class RasterStabilityTests(unittest.TestCase):
    def test_block_average_preserves_fractional_rgb_and_variance_identity(self):
        reference=np.array([[[3,4,5],[6,7,8]]],dtype=np.uint8)
        image=np.arange(24,dtype=np.uint8).reshape(2,4,3)
        average=block_mean(image,2)
        np.testing.assert_array_equal(average,np.array([[[7.5,8.5,9.5],[13.5,14.5,15.5]]]))
        repeat=lambda a:np.repeat(np.repeat(a,2,axis=0),2,axis=1)
        self.assertAlmostEqual(mse(repeat(reference),image),mse(reference,average)+mse(repeat(average),image),places=12)
        with self.assertRaises(ValueError):block_mean(image,3)

    def test_ranking_has_no_implicit_tie_tolerance_or_phantom_runner_up(self):
        self.assertEqual(rankings({'normal':1.,'end':1.-1e-12})['winner'],'end')
        self.assertEqual(rankings({'end':1.,'normal':1.})['winner'],'normal')
        self.assertIsNone(rankings({'normal':1.})['margin_rgb2'])

    def test_vector_winding_hole_and_painter_order(self):
        outer=rectangle(0,0,10,10)
        inner=rectangle(3,3,7,7)
        backwards=[curve[::-1] for curve in inner[::-1]]
        blue=ET.Element('path',fill='#143D69')
        coral=ET.Element('path',fill='#EF6548')
        self.assertEqual(paint_label([blue],[outer+backwards],[5,5]),0)
        self.assertEqual(paint_label([blue],[outer+backwards],[2,5]),1)
        self.assertEqual(paint_label([blue,coral],[outer,inner],[5,5]),2)
        blue.set('fill-rule','evenodd')
        self.assertEqual(paint_label([blue],[outer+inner],[5,5]),0)

    def test_line_certificate_detects_curved_crossing_not_just_sampled_colors(self):
        square=rectangle(0,0,10,10)
        self.assertEqual(line_crossings([square],[2,2],[8,8]),[])
        self.assertEqual(len(line_crossings([square],[-1,5],[11,5])),2)
        # True cubic parabola y=(2t-1)^2 crosses y=.25 twice.
        curve=np.array([[0,1],[1/3,-1/3],[2/3,-1/3],[1,1]])
        hits=line_crossings([[curve]],[-1,.25],[2,.25])
        np.testing.assert_allclose(sorted(h['t'] for h in hits),[.25,.75],atol=1e-12)
        np.testing.assert_allclose(roots(power(curve)[:,1]-np.array([.25,0,0,0])),[.25,.75],atol=1e-12)


if __name__=='__main__':unittest.main()
