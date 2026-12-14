import unittest
from check import ROOT, evaluate


class Examples(unittest.TestCase):
    def test_saturating(self):
        result = evaluate("digital", (ROOT / "digital/reference.v").read_bytes())
        self.assertEqual(result["passed"], 65536)
        self.assertEqual(result["score"], 10000)

    def test_wrapping_is_not_saturating(self):
        source = b"module sat_add(input [7:0] a,b,output [7:0] y);assign y=a+b;endmodule"
        result = evaluate("digital", source)
        self.assertEqual(result["passed"], 49152)
        self.assertEqual(result["score"], 7500)

    def test_rc(self):
        result = evaluate("analog", (ROOT / "analog/reference.json").read_bytes())
        self.assertAlmostEqual(result["cutoff_hz"], 100000, delta=10)
        self.assertGreaterEqual(result["score"], 9999)

    def test_invalid(self):
        for params in [b'{"r_ohm":1,"c_pf":10}', b'{"r_ohm":"1k","c_pf":100}']:
            with self.assertRaises(ValueError):
                evaluate("analog", params)
