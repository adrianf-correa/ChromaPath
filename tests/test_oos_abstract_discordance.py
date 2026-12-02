import unittest
import numpy as np
from tools.oos_abstract_discordance import partitions, intersections, painter, subset
from tools.splice_raster_pixel_audit import parse


class AbstractDiscordanceTests(unittest.TestCase):
    def test_pixel_partition_is_exhaustive_and_disjoint(self):
        palette=[(0,0,0),(128,128,128),(255,255,255)]
        ref=np.array([[[0,0,0],[0,0,0],[0,0,0],[0,0,0]]],dtype=np.uint8)
        normal=np.array([[[128,128,128],[0,0,0],[2,2,2],[128,128,128]]],dtype=np.uint8)
        chosen=np.array([[[0,0,0],[128,128,128],[3,3,3],[255,255,255]]],dtype=np.uint8)
        _,masks=partitions(ref,normal,chosen,palette)
        self.assertEqual([m.sum() for m in masks.values()],[1,1,1,1])

    def test_cubic_intersection_finds_transverse_crossing(self):
        a=np.array([[0.,0.],[1.,1.],[2.,2.],[3.,3.]])
        b=np.array([[0.,3.],[1.,2.],[2.,1.],[3.,0.]])
        hit=intersections(a,b)
        self.assertEqual(len(hit),1)
        np.testing.assert_allclose(hit[0][:2],[.5,.5],atol=1e-8)

    def test_cubic_intersection_rejects_disjoint_bounds(self):
        a=np.array([[0.,0.],[1.,1.],[2.,2.],[3.,3.]])
        self.assertEqual(intersections(a,a+10),[])

    def test_painter_reports_actual_layer_and_fill(self):
        d='M0 0 C0 0 4 0 4 0 C4 0 4 4 4 4 C4 4 0 4 0 4 C0 4 0 0 0 0 Z'
        svg=f'<svg width="4" height="4"><path d="{d}" fill="#123456"/><path d="{d}" fill="#ABCDEF"/></svg>'
        result=painter(*parse(svg),[2,2])
        self.assertEqual(result['containing_paths'],[0,1])
        self.assertEqual(result['dominant_path'],1)
        self.assertEqual(result['dominant_fill'],'#ABCDEF')
        isolated=subset(svg,[0])
        self.assertEqual(painter(*parse(isolated),[2,2])['dominant_fill'],'#123456')


if __name__=='__main__':unittest.main()
