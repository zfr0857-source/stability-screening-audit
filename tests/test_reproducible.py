import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import run_pipeline as run
from pipeline import loaders


class Reproducibility(unittest.TestCase):
    def test_input_manifest(self):
        loaders.verify_inputs()

    def test_deterministic_output(self):
        first = json.dumps(run.compute(), sort_keys=True)
        second = json.dumps(run.compute(), sort_keys=True)
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main(verbosity=2)
