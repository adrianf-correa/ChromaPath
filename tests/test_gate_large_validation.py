import unittest
import numpy as np
from tools.gate_large_validation import nearest_colors_bands
from tools.development_oos_review import nearest_colors


class LargePaletteProxyTests(unittest.TestCase):
    def test_labels_exact_across_multiple_block_boundaries(self):
        rng=np.random.default_rng(33);image=rng.integers(0,256,(137,241,3),dtype=np.uint8)
        palette=[(0,0,0),(8,38,82),(42,198,224),(255,255,255),(255,76,76)]
        np.testing.assert_array_equal(nearest_colors_bands(image,palette),nearest_colors(image,palette))

    def test_equal_distance_tie_and_noncontiguous_input(self):
        image=np.full((11,13,3),127,dtype=np.uint8)[:,::2]
        palette=[(126,126,126),(128,128,128)]
        np.testing.assert_array_equal(nearest_colors_bands(image,palette),nearest_colors(image,palette))
        self.assertTrue((nearest_colors_bands(image,palette)==0).all())
