import io
import unittest
import numpy as np
from src.oracle import core
from tools.oracle_perf.transport import integrate_fast,integrate_pipe,read_exact


class ExactIntegrationTests(unittest.TestCase):
    def test_vector_horizontal_sum_matches_original(self):
        rng=np.random.default_rng(1203)
        for scale in (1,2,3,4,8,16):
            for phase in ((0.,0.),(.5,0.),(0.,.5),(.5,.5),(.25,.75),(.12,.34)):
                for pad in (1,3):
                    with self.subTest(scale=scale,phase=phase,padding=pad):
                        a=rng.integers(0,256,(67*scale+2*pad,9*scale+2*pad,3),dtype=np.uint8)
                        np.testing.assert_array_equal(integrate_fast(a,scale,9,67,phase,pad),
                                                      core.integrate_bands(a,scale,9,67,phase,pad))

    def test_pipe_consumes_exact_frame_and_preserves_halos(self):
        rng=np.random.default_rng(1317)
        for scale in core.SCALES:
            for phase in core.PHASES:
                for pad in (1,3):
                    for height in (1,63,64,65,129):
                        with self.subTest(scale=scale,phase=phase,pad=pad,height=height):
                            a=rng.integers(0,256,(height*scale+2*pad,7*scale+2*pad,3),dtype=np.uint8)
                            for fast in (False,True):
                                stream=io.BytesIO(a.tobytes()+b"next-header")
                                actual=integrate_pipe(stream,a.shape,scale,(7,height),phase,pad,fast)
                                np.testing.assert_array_equal(actual,core.integrate_bands(a,scale,7,height,phase,pad))
                                self.assertEqual(stream.read(),b"next-header")

    def test_incomplete_frame_is_not_accepted(self):
        with self.assertRaises(EOFError):read_exact(io.BytesIO(b"abc"),4)

    def test_float_input_is_not_silently_quantized(self):
        with self.assertRaises(ValueError):integrate_fast(np.zeros((4,4,3)),2,1,1,(0,0))


if __name__=="__main__":unittest.main()
