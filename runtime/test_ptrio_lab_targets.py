import unittest
from ptrio_lab_core import TARGETS, grupo, groups_of, chance

class TargetSemanticsTests(unittest.TestCase):
    def test_targets_are_five_positions_plus_aggregate(self):
        self.assertEqual(TARGETS, ("G1","G2","G3","G4","G5","TODOS"))

    def test_each_position_is_independent(self):
        draw = ("2026-12-22", "09:00", ("0001","0005","0009","0013","0017"))
        self.assertEqual(groups_of(draw,"G1"), [1])
        self.assertEqual(groups_of(draw,"G2"), [2])
        self.assertEqual(groups_of(draw,"G3"), [3])
        self.assertEqual(groups_of(draw,"G4"), [4])
        self.assertEqual(groups_of(draw,"G5"), [5])
        self.assertEqual(groups_of(draw,"TODOS"), [1,2,3,4,5])

    def test_0000_is_missing_not_group_25(self):
        self.assertIsNone(grupo("0000"))
        draw = ("2026-12-22","09:00",("0000","0005","0009","0013","0017"))
        self.assertEqual(groups_of(draw,"G1"), [])
        self.assertEqual(groups_of(draw,"TODOS"), [2,3,4,5])

    def test_chance_base(self):
        self.assertAlmostEqual(chance("G1",3), .12)
        self.assertAlmostEqual(chance("G5",3), .12)
        self.assertAlmostEqual(chance("TODOS",3), 1 - (22*21*20*19*18)/(25*24*23*22*21))
        self.assertGreater(chance("TODOS",3), .5)

if __name__ == "__main__":
    unittest.main()
