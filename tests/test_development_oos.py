import json
import tempfile
import unittest
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
from tools.development_oos_fixtures import SCENES, SIZES, reference_svg
from tools.development_oos_audit import freeze
from tools.development_oos_review import nearest_colors, mask_topology, contacts


class DevelopmentOosTests(unittest.TestCase):
    def test_definitions_are_unique_and_reproducible(self):
        scenes=[reference_svg(s,w) for s in SCENES for w in SIZES]
        self.assertEqual(len(scenes),16)
        self.assertEqual(len(set(scenes)),16)
        for s in SCENES:
            for w in SIZES:
                text=reference_svg(s,w);root=ET.fromstring(text)
                self.assertEqual(text,reference_svg(s,w))
                self.assertEqual(int(root.get('height')),w*3//4)
                self.assertEqual(root.get('viewBox'),'0 0 240 180')
                self.assertNotIn('<circle',text)
                self.assertNotIn('<g transform',text)

    def test_freeze_rejects_changes(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'registration.json';freeze(p,{'cases':['a']})
            freeze(p,{'cases':['a']})
            with self.assertRaises(AssertionError):freeze(p,{'cases':['b']})
            self.assertEqual(json.loads(p.read_text()),{'cases':['a']})

    def test_nearest_palette_matches_direct_distance(self):
        colors=np.array([[255,255,255],[20,61,105],[239,101,72]])
        im=np.array([[[4,80,90],[199,89,64]],[[255,255,254],[122,122,122]]])
        expected=np.sum((im[:,:,None]-colors)**2,axis=-1).argmin(axis=-1)
        np.testing.assert_array_equal(nearest_colors(im,colors),expected)

    def test_topology_distinguishes_diagonal_contact(self):
        mask=np.eye(3,dtype=bool);t=mask_topology(mask)
        self.assertEqual(t['components4'],3)
        self.assertEqual(t['components8'],1)
        self.assertEqual(t['holes'],0)

    def test_contact_length_scales_and_is_symmetric(self):
        lab=np.array([[0,1],[0,1]])
        self.assertEqual(contacts(lab,0,2),{'1':1.0})
        self.assertEqual(contacts(lab,1,2),{'0':1.0})


if __name__=='__main__':unittest.main()
