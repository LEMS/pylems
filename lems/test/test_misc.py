"""
Misc tests.

File: test_misc.py

Copyright 2023 LEMS contributors
Author: Ankur Sinha <sanjay DOT ankur AT gmail DOT com>
"""


import unittest
import os
import tempfile
from unittest.mock import patch

from lems.base.errors import SimBuildError
from lems.model.model import Model
from lems.run import run
from lems.sim.runnable import Runnable


class TestExposure(unittest.TestCase):

    """Test getting exposures from LEMS models"""

    def test_exposure_getters(self):
        model = Model(include_includes=True, fail_on_missing_includes=True)
        file_name = (
            os.path.dirname(os.path.abspath(__file__)) + "/test_exposure_listing.xml"
        )
        model.import_from_file(file_name)
        exp_list = model.list_exposures()
        for c, es in exp_list.items():
            # iaf1 defines v as an exposure
            if c.id == "example_iaf1_cell":
                self.assertTrue("v" in es)
            # iaf2 extends iaf1 and so should inherit v
            if c.id == "example_iaf2_cell":
                self.assertTrue("v" in es)

        paths = model.list_recording_paths_for_exposures(substring="", target="net1")
        self.assertTrue("net1/p1[0]/v" in paths)
        self.assertTrue("net1/p1[1]/v" in paths)
        self.assertTrue("net1/p1[2]/v" in paths)
        self.assertTrue("net1/p1[3]/v" in paths)
        self.assertTrue("net1/p1[4]/v" in paths)
        self.assertTrue("net1/p2[0]/v" in paths)


class TestRunnableNames(unittest.TestCase):
    def test_valid_variables_and_initial_values(self):
        runnable = Runnable("c1", None)
        runnable.add_instance_variable("v", "-1.25e-3")
        runnable.add_derived_variable("current_1")
        self.assertEqual(runnable.v, -1.25e-3)
        self.assertEqual(runnable.v_shadow, -1.25e-3)
        self.assertEqual(runnable.current_1, 0)
        self.assertEqual(runnable.current_1_shadow, 0)

    def test_invalid_names_do_not_change_runnable(self):
        runnable = Runnable("c1", None)
        for name in ("", "1x", "a-b", "class", "X=__import__('os').system('id')#", None):
            with self.subTest(name=name):
                with self.assertRaises(SimBuildError):
                    runnable.add_instance_variable(name, 0)
                with self.assertRaises(SimBuildError):
                    runnable.add_derived_variable(name)
        self.assertEqual(runnable.instance_variables, [])
        self.assertEqual(runnable.derived_variables, [])

    def test_invalid_initial_value_is_not_executed(self):
        runnable = Runnable("c1", None)
        with patch("os.system") as system:
            with self.assertRaises(SimBuildError):
                runnable.add_instance_variable("v", "__import__('os').system('id')")
            system.assert_not_called()
        self.assertEqual(runnable.instance_variables, [])
        self.assertNotIn("v", runnable.__dict__)

    def test_model_variable_names_and_property_defaults(self):
        template = """<Lems>
  <Target component="c1"/>
  <Dimension name="none"/>
  <ComponentType name="Cell">
    {declaration}
  </ComponentType>
  <Component id="c1" type="Cell"/>
</Lems>"""
        declarations = (
            ('<Dynamics><StateVariable name="v" dimension="none"/></Dynamics>', False),
            ('<Dynamics><StateVariable name="X=__import__(\'os\').system(\'id\')#" dimension="none"/></Dynamics>', True),
            ('<Property name="weight" dimension="none" defaultValue="1"/>', False),
            ('<Property name="weight" dimension="none" defaultValue="__import__(\'os\').system(\'id\')"/>', True),
        )
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "model.xml")
            for declaration, invalid in declarations:
                with self.subTest(declaration=declaration):
                    with open(path, "w") as model_file:
                        model_file.write(template.format(declaration=declaration))
                    with patch("os.system") as system:
                        if invalid:
                            with self.assertRaises(SimBuildError):
                                run(path, nogui=True)
                        else:
                            run(path, nogui=True)
                        system.assert_not_called()


if __name__ == "__main__":
    unittest.main()
