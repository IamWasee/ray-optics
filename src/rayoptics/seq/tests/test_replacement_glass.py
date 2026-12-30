import json
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from opticalglass import modelglass as mg
from opticalglass import opticalmedium as om

from rayoptics.codev import cmdproc
from rayoptics.seq.medium import create_replacement_glass

lens_file = (Path(__file__).resolve().parents[2] / 'codev' / 'tests' / 
             'landscape_lens.seq')


class TestReplacementGlass(unittest.TestCase):
    def test_name_and_catalog(self):
        for definition in (['N-BK7', 'Schott'], 
                           "gfact.create_glass('N-BK7', 'Schott')"):
            glass = create_replacement_glass(definition)
            self.assertEqual(glass.name(), 'N-BK7')

    def test_constant_index(self):
        glass = create_replacement_glass("om.ConstantIndex(1.5, 'plastic')")
        self.assertIsInstance(glass, om.ConstantIndex)
        self.assertEqual((glass.name(), glass.calc_rindex(550.)), 
                         ('plastic', 1.5))

    def test_interpolated_medium(self):
        glass = create_replacement_glass(
            "om.InterpolatedMedium('D-ZK3M', cat='LightPath', "
            "pairs=[(2352.4, 1.555),(1014.0, 1.575),(589.3, 1.586),"
            "(486.1, 1.593),(365.0, 1.610)])")
        self.assertEqual((glass.name(), glass.catalog_name()), 
                         ('D-ZK3M', 'LightPath'))
        self.assertAlmostEqual(float(glass.calc_rindex(589.3)), 1.586)

    def test_model_glass(self):
        glass = create_replacement_glass("mg.ModelGlass(1.5168, 64.2, 'g')")
        self.assertIsInstance(glass, mg.ModelGlass)

    def test_code_is_refused(self):
        for definition in ("print('x') or om.ConstantIndex(1.5, 'g')",
                           "om.ConstantIndex(max(1.5, 1.4), 'g')",
                           "om.ConstantIndex(*[1.5, 'g'])",
                           "om.np.float64(1.5)",
                           "__import__('os').getcwd()",
                           "om.ConstantIndex",
                           "not python"):
            with self.subTest(definition=definition):
                with self.assertRaisesRegex(ValueError, 'replacement glass'):
                    create_replacement_glass(definition)

    def test_smx_next_to_lens(self):
        with TemporaryDirectory() as folder:
            lens = Path(shutil.copy(lens_file, folder))
            smx = lens.with_suffix('.smx')

            smx.write_text(json.dumps(
                {'MYGLASS': "om.ConstantIndex(1.5, 'MYGLASS')"}))
            cmdproc.read_lens(lens)

            smx.write_text(json.dumps(
                {'MYGLASS': "print('x') or om.ConstantIndex(1.5, 'MYGLASS')"}))
            with self.assertRaisesRegex(ValueError, 'replacement glass'):
                cmdproc.read_lens(lens)


if __name__ == '__main__':
    unittest.main()
