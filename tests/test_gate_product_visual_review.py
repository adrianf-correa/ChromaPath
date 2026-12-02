import unittest
import numpy as np
from tools.gate_product_visual_review import visible_bbox,difference_display,rgb_view


class ProductVisualPresentationTests(unittest.TestCase):
    def test_identical_render_has_no_changed_crop(self):
        a=np.zeros((40,48,3),dtype=np.uint8)
        self.assertIsNone(visible_bbox(a,a))

    def test_bbox_crosses_band_and_includes_all_nonzero_differences(self):
        a=np.zeros((1040,80,3),dtype=np.uint8);b=a.copy();b[511,17,0]=1;b[1025,65,2]=1
        box=visible_bbox(a,b,8,2)
        self.assertEqual(box['changed_bbox_8x'],[17,511,66,1026])
        self.assertEqual(box['crop_native'],[0,61,10,130])

    def test_absolute_channel_display_fixed_gain_no_input_mutation(self):
        a=np.array([[[10.,30.,50.]]]);b=np.array([[[10.25,28.,55.]]])
        np.testing.assert_array_equal(difference_display(a,b),np.array([[[2,16,40]]],dtype=np.uint8))
        np.testing.assert_array_equal(a,np.array([[[10.,30.,50.]]]))

    def test_display_rounding_clamping_not_a_score(self):
        np.testing.assert_array_equal(rgb_view(np.array([[[-1,128.6,300]]])),np.array([[[0,129,255]]],dtype=np.uint8))

    def test_unaligned_views_rejected(self):
        with self.assertRaises(ValueError):difference_display(np.zeros((2,2,3)),np.zeros((2,3,3)))
        with self.assertRaises(ValueError):visible_bbox(np.zeros((2,2,3)),np.zeros((2,3,3)))
