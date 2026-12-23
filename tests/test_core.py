import unittest
from pathlib import Path

import numpy as np

from radiotwin.ml import features, samples
from radiotwin.policy import MODES, decide, metrics
from radiotwin.radio import fspl, read, sinr, db
from radiotwin.regression import compare


class Smoke(unittest.TestCase):
    def test_free_space(self):
        self.assertAlmostEqual(fspl(100, 3.5e9), 83.33, delta=.01)
        self.assertAlmostEqual(fspl(200, 3.5e9)-fspl(100, 3.5e9), 6.0206, places=4)

    def test_interference(self):
        np.testing.assert_allclose(sinr([2, 1, 3], .5, 1), [2/3, 1/3.5, 3/2.5])
        self.assertEqual(sinr([1e20, 1, 2], 1, 1)[0], 2.5e19)
        self.assertRaises(ValueError, sinr, [1, 2], -1)

    def test_overlap(self):
        p = np.random.default_rng(42).random((3, 5000))
        self.assertLessEqual(((sinr(p, 1) >= 1).sum(0)).max(), 1)
        self.assertTrue((sinr([1, 1], .5) >= 1).all())

    def test_causality(self):
        a = np.random.default_rng(8).normal(size=(2, 10, 3))
        b = a.copy()
        b[:, 6:] = 99
        np.testing.assert_equal(features(a, a)[:, :6], features(b, b)[:, :6])
        for mode in MODES:
            np.testing.assert_equal(decide(a, a, a, mode, 3, 2, .25)[:, :6],
                                    decide(b, b, b, mode, 3, 2, .25)[:, :6])
        x, y = samples(a, a)
        np.testing.assert_equal(y, (a[:, 4:] < 0).ravel())
        np.testing.assert_equal(x[:, 7], a[:, 3:-1].ravel())

    def test_missing(self):
        self.assertTrue(np.isnan(db(np.array([0, -1, np.nan]))).all())
        a = np.array([[[2., 1], [np.nan, np.nan], [0, -1], [-2, -1]]])
        for mode in MODES:
            c = decide(a, a, a, mode, 3, 2, .25)
            m = metrics(c, a)
            self.assertEqual((m["missing"], m["reacquisitions"], m["low"]), (1, 1, 1))
        self.assertIsNone(metrics(np.full((1, 4), -1), a)["p05_db"])

    def test_state(self):
        a = np.array([[[2., 1], [-1, 5], [-1, 5], [7, 1]]])
        for mode, expected in zip(MODES, [[0,1,1,0], [0,0,1,1], [0,1,1,1],
                                         [0,1,1,1], [0,1,1,1]]):
            np.testing.assert_equal(decide(a, a, a*np.nan, mode, 3, 2, .25)[0], expected)
        p = np.array([[[.9, .1]]*4])
        b = np.abs(a)
        self.assertEqual(decide(b, b, p, "predictive", 3, 2, .25)[0, 1], 1)
        self.assertEqual(metrics(np.array([[0,1,0,0]]), b)["pingpong"], 1)

    def test_isolation(self):
        for name, split in [("test_01","train"), ("test_01","dev"), ("val_01","train"),
                            ("train_01","test")]:
            self.assertRaises(ValueError, read, Path(name+".npz"), split)

    def test_regression(self):
        r = dict(scenario="x", load=1, pattern="rows", policy="sticky", steps=4, low=2)
        self.assertTrue(compare([r], [r], {"low":0})[0]["passed"])
        self.assertFalse(compare([r], [dict(r, low=3)], {"low":0})[0]["passed"])
