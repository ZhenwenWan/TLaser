"""Streamlit renders both languages and all four independent workspaces."""
from pathlib import Path
import unittest
from streamlit.testing.v1 import AppTest

ROOT=Path(__file__).resolve().parents[1]


class TLaser1DUITests(unittest.TestCase):
    def test_bilingual_workspaces_and_configuration(self):
        app=AppTest.from_file(str(ROOT/"app_tlaser1d.py"),default_timeout=90).run()
        self.assertEqual(len(app.exception),0,[e.message for e in app.exception])
        self.assertEqual(app.title[0].value,"TLaser1D")
        for name in ["PINN surrogate","Calibrator","Inverse designer","Simulator"]:
            app.radio(key="laser1d_workspace").set_value(name).run()
            self.assertEqual(len(app.exception),0,[e.message for e in app.exception])
        app.selectbox(key="laser1d_language").set_value("CN").run()
        self.assertEqual(len(app.exception),0,[e.message for e in app.exception])
        for name in ["PINN 代理模型","参数标定","逆向设计","模拟器"]:
            app.radio(key="laser1d_workspace").set_value(name).run()
            self.assertEqual(len(app.exception),0,[e.message for e in app.exception])


if __name__=="__main__":
    unittest.main()
