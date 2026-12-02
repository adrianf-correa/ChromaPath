"""Exact area integration on a shifted grid must preserve native coordinates."""
import unittest
import numpy as np
from tools.splice_raster_sampling_audit import integrate_cells,sampling_svg,comparisons
from tools.splice_raster_stability_audit import rankings
from tools.splice_raster_stability_audit import block_mean
import xml.etree.ElementTree as ET


class SamplingIntegrationTests(unittest.TestCase):
    def test_common_score_drift_overlaps_absolute_intervals_but_preserves_matched_order(self):
        rows=[]
        for drift in (-10.,0.,10.):
            scores={'normal':20+drift,'end':19+drift}
            rows.append({'scores':scores,'ranking':rankings(scores)})
        result=comparisons(rows,['normal','end'])
        self.assertIsNone(result['absolute_separated_candidate'])
        self.assertEqual(result['paired_dominant_candidate'],'end')
        self.assertEqual(result['pairwise']['end']['normal']['paired_other_minus_candidate']['sd_population'],0.)

    def test_actual_sampling_flip_cannot_be_hidden_by_average_score(self):
        scores=[{'normal':10.,'end':9.},{'normal':9.,'end':10.}]
        rows=[{'scores':s,'ranking':rankings(s)} for s in scores]
        result=comparisons(rows,['normal','end'])
        self.assertIsNone(result['paired_dominant_candidate'])
        self.assertEqual(result['unique_realization_winners'],['end','normal'])

    def test_fractional_cell_areas_match_analytic_rectangle_overlap(self):
        image=np.zeros((4,4,3),dtype=np.uint8)
        image[1,1]=100;image[1,3]=40;image[3,1]=20;image[3,3]=80
        # Native footprint: [1.25,3.25] x [1.5,3.5].
        # Four nonzero cells contribute .75*.5, .25*.5, .75*.5, .25*.5.
        expected=(100*.375+40*.125+20*.375+80*.125)/4
        np.testing.assert_array_equal(integrate_cells(image,2,1,1,(.25,.5)),np.full((1,1,3),expected))
        np.testing.assert_array_equal(integrate_cells(np.full((4,4,3),83,dtype=np.uint8),2,1,1,(.25,.5)),np.full((1,1,3),83.))

    def test_integer_origin_and_zero_phase_are_exact_not_interpolated(self):
        image=np.arange(6*8*3,dtype=np.uint8).reshape(6,8,3)
        np.testing.assert_array_equal(integrate_cells(image,2,3,2,(0.,0.)),block_mean(image[1:5,1:7],2))
        extended=np.pad(image,((2,2),(2,2),(0,0)),constant_values=211)
        np.testing.assert_array_equal(integrate_cells(image,2,3,2,(.5,.5)),integrate_cells(extended,2,3,2,(.5,.5),3))

    def test_viewport_changes_sampling_origin_without_moving_original_paths(self):
        source='<svg xmlns="http://www.w3.org/2000/svg" width="2" height="3"><path d="M0 0 C0 1 1 1 1 0 Z" fill="#123456"/></svg>'
        original=ET.fromstring(source);wrapped=ET.fromstring(sampling_svg(source,4,(.25,.75)))
        self.assertEqual(ET.tostring(original[0]),ET.tostring(wrapped[0][0]))
        lo_x,lo_y,w,h=map(float,wrapped.get('viewBox').split())
        self.assertEqual((-4*lo_x,-4*lo_y),(1.25,1.75))
        self.assertEqual((4*w,4*h),(10,14))
        self.assertEqual((wrapped[0].get('x'),wrapped[0].get('y')),('0','0'))


if __name__=='__main__':unittest.main()
