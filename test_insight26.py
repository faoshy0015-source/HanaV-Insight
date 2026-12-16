import tempfile
import unittest
import pandas as pd
from insight_engine import build, archive, measure


def sample():
    return pd.DataFrame(
        [
            (
                d,
                str(c).zfill(6),
                "KOSPI",
                "Test" + str(c),
                "Tech",
                100 + c * j,
                1e7,
                100 * c,
                30 * c,
            )
            for j, d in enumerate(pd.bdate_range("2026-01-01", periods=41))
            for c in range(1, 5)
        ],
        columns="date code market name sector close turnover foreign_krw institution_krw".split(),
    )


class Research(unittest.TestCase):
    def test_score(self):
        p = sample()
        p.loc[100, "institution_krw"] = None
        y = build(p)
        self.assertEqual(len(y), 3)
        self.assertTrue(y.score.between(0, 100).all())
        self.assertTrue(y.dual.all())
        self.assertEqual(y.Fdays.min(), 21)

    def test_lab(self):
        p = sample()
        with tempfile.TemporaryDirectory() as folder:
            path = folder + "/research.db"
            for segment in [p.iloc[:84], p.iloc[:84], p.iloc[-84:]]:
                archive(segment, build(segment), path)
            data = measure(path, 0)
            self.assertEqual(len(data), 12)
            self.assertAlmostEqual(
                data.query('거래일==20 and 코드=="000001"').수익률.iloc[0], 100 / 6
            )
            self.assertEqual(data.MDD.min(), 0)


if __name__ == "__main__":
    unittest.main()
