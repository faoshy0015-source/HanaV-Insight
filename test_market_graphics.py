import unittest
from unittest.mock import patch

import pandas as pd
import market_graphics as visual


class Summary(unittest.TestCase):
    @patch.object(visual, 'draw')
    def test_rank(self, draw):
        visual.ranking("ETF", [('abc', None), ('x', float('nan'))])
        draw.assert_not_called()
        visual.ranking("ETF", [('abc',1),('<bad>',2)])
        html=draw.call_args.args[0]
        self.assertLess(html.index('&lt;bad&gt;'),html.index('abc'))
        self.assertIn("width:50.000%",html)

    @patch.object(visual, 'draw')
    def test_stale(self, draw):
        visual.futures([{'선물 월물':'F','상태':'지연','1분(%)':1}])
        self.assertNotIn('+1.00%',draw.call_args.args[0])
        self.assertIn('대기',draw.call_args.args[0])

    @patch.object(visual, 'draw')
    def test_missing(self, draw):
        visual.net_flows(pd.DataFrame({'외국인':[1]*5,'기관':[None]*5}))
        self.assertEqual(draw.call_args.args[0].count('—'),2)
        visual.scorecard({'total':None,'coverage':55,'partial':True})
        self.assertIn('미산출',draw.call_args.args[0])
