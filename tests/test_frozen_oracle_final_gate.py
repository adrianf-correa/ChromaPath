"""Pure adapter tests: no ignored corpus/artifacts required in a checkout."""
import json
import unittest
from unittest.mock import Mock, patch
from tools import frozen_oracle_final_gate as gate
from tools.frozen_oracle_gate_report import topology_delta


class FrozenFinalGateTests(unittest.TestCase):
    def test_adapter_does_not_replace_candidate_or_score_functions(self):
        old_out=gate.audit.OUT;old_verify=gate.audit.verify_corpus
        functions=[gate.audit.candidates,gate.audit.trace,gate.audit.evaluate,
                   gate.audit.comparisons,gate.audit.integrate_cells,gate.audit.mse]
        with patch.object(gate,'verify',return_value={}):
            with gate.adapter([]):
                self.assertEqual(gate.audit.verify_corpus(),dict(cases=[]))
                self.assertEqual(gate.audit.OUT,gate.OUT)
                self.assertEqual(functions,[gate.audit.candidates,gate.audit.trace,gate.audit.evaluate,
                    gate.audit.comparisons,gate.audit.integrate_cells,gate.audit.mse])
        self.assertEqual(gate.audit.OUT,old_out)
        self.assertIs(gate.audit.verify_corpus,old_verify)

    def test_frozen_protocol_has_all_27_realizations(self):
        p=gate.audit.PROTOCOL
        self.assertEqual(len(p['scales'])*(len(p['phases_high_resolution_pixels'])+1),27)
        self.assertEqual(p['scales'],[2,4,8])

    def test_frozen_implementation_hash_mismatch_stops_validation(self):
        manifest=Mock();manifest.read_text.return_value=json.dumps(dict(critical_implementation_sha256={'example.bin':'expected'}))
        with patch.object(gate,'FROZEN',manifest),patch.object(gate.audit,'sha',return_value='changed'):
            with self.assertRaisesRegex(AssertionError,'Frozen candidate changed'):
                gate.verify()

    def test_component_area_change_is_not_a_topology_change(self):
        a={'1':dict(components=1,holes=0,areas=[10])}
        b={'1':dict(components=1,holes=0,areas=[20])}
        self.assertEqual(topology_delta(a,b),{})
        b['1']['components']=2
        self.assertEqual(topology_delta(a,b),{'1':{'components':[1,2]}})
