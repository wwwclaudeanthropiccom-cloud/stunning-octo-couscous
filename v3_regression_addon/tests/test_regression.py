import unittest
import pandas as pd
from llm_data_lab.regression import make_pipeline, dataset_fingerprint

class RegressionTests(unittest.TestCase):
    def test_mixed_type_pipeline(self):
        X = pd.DataFrame({"kind": ["a","b","a","c","b","a"], "x":[1.,2.,3.,4.,5.,6.]})
        y = pd.Series([2.,4.,6.,8.,10.,12.])
        model = make_pipeline(X, "Ridge")
        model.fit(X, y)
        self.assertEqual(len(model.predict(X)), len(y))

    def test_fingerprint_stable(self):
        frame = pd.DataFrame({"a":[1,2], "b":["x","y"]})
        self.assertEqual(dataset_fingerprint(frame), dataset_fingerprint(frame.copy()))

if __name__ == "__main__":
    unittest.main()
