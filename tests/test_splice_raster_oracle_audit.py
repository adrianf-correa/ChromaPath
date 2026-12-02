"""Guard independent validation, equivalent output aliases and exact ties."""
import unittest
import numpy as np
from tools.geometry_metrics import palette_labels
from tools.splice_raster_oracle_audit import color_error, choose, geometry_groups, SAVED


class RasterOracleTests(unittest.TestCase):
    def test_rgb_winner_can_lose_independent_incorrect_color_area(self):
        reference=np.zeros((1,2,3),dtype=np.uint8)
        normal=np.array([[[200,200,200],[0,0,0]]],dtype=np.uint8)
        end=np.full_like(reference,129)
        scores={'normal':color_error(reference,normal),'end':color_error(reference,end)}
        self.assertEqual(choose(scores,{'normal':{},'end':{}}),'end')
        palette=((0,0,0),(255,255,255))
        self.assertEqual(np.count_nonzero(palette_labels(normal,palette)),1)
        self.assertEqual(np.count_nonzero(palette_labels(end,palette)),2)

    def test_different_raw_fits_deduplicate_only_after_final_geometry(self):
        final=[[0.,0.],[1.,0.],[2.,1.],[3.,1.]]
        states={saved:{'controls':[[i]*2]*4,'emitted_controls':final}
            for i,saved in enumerate(SAVED.values())}
        groups=geometry_groups(states)
        self.assertEqual(list(groups),['normal'])
        self.assertEqual(groups['normal']['aliases'],['normal','start','end','both'])

    def test_exact_composite_equivalence_keeps_normal_without_phantom_preference(self):
        reference=np.array([[[10,20,30],[40,50,60]]],dtype=np.uint8)
        actual=np.array([[[11,20,30],[40,51,60]]],dtype=np.uint8)
        scores={n:color_error(reference,actual.copy()) for n in ('normal','start','end','both')}
        self.assertEqual(choose(scores,{n:{} for n in scores}),'normal')
        self.assertEqual(len({s['sse_rgb2'] for s in scores.values()}),1)


if __name__=='__main__': unittest.main()
