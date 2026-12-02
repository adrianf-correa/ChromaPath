"""No corpus required; the frozen integrator is the numeric reference."""
import unittest
import numpy as np
from tools.gate_strip_infrastructure import integrate_bands
from tools.splice_raster_sampling_audit import integrate_cells, PHASES


class ExactBandIntegrationTests(unittest.TestCase):
    def test_all_factors_phases_and_origin_controls_exact(self):
        rng=np.random.default_rng(1042)
        for s in (2,4,8):
            for phase,pad in [*((p,1) for p in PHASES),((.5,.5),3)]:
                image=rng.integers(0,256,(13*s+2*pad,11*s+2*pad,3),dtype=np.uint8)
                expected=integrate_cells(image,s,11,13,phase,pad)
                for rows in (1,2,7,64):
                    with self.subTest(s=s,phase=phase,pad=pad,rows=rows):
                        np.testing.assert_array_equal(integrate_bands(image,s,11,13,phase,pad,rows),expected)

    def test_fractional_vertical_halo_across_every_band_boundary(self):
        s=8;pad=3;h,w=17,3
        image=np.zeros((h*s+2*pad,w*s+2*pad,3),dtype=np.uint8)
        image[::s,:,0]=255;image[:,::s,1]=197
        expected=integrate_cells(image,s,w,h,(.75,.75),pad)
        np.testing.assert_array_equal(integrate_bands(image,s,w,h,(.75,.75),pad,1),expected)

    def test_float64_no_requantization(self):
        im=np.zeros((10,10,3),dtype=np.uint8);im[1,1,0]=1
        actual=integrate_bands(im,8,1,1,(.25,.25))
        self.assertEqual(actual.dtype,np.float64)
        self.assertGreater(actual[0,0,0],0)
        self.assertLess(actual[0,0,0],1)
        np.testing.assert_array_equal(actual,integrate_cells(im,8,1,1,(.25,.25)))

    def test_rejects_wrong_registered_grid_and_invalid_row_count(self):
        with self.assertRaises(ValueError):integrate_bands(np.zeros((10,10,3),dtype=np.uint8),8,2,2,(0,0))
        with self.assertRaises(ValueError):integrate_bands(np.zeros((10,10,3),dtype=np.uint8),8,1,1,(0,0),native_rows=0)
