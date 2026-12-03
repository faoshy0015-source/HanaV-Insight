import unittest
from marketboard_engine import candidates, parse_ticks, metrics, snapshot_delta, rank_movers, FIELDS

class BoardTests(unittest.TestCase):
    def test_round_robin(self):
        self.assertEqual(list(candidates({"a":[{"code":"a"},{"code":"b"}],"b":[{"code":"c"}]},2)),["a","c"])
    def test_tick(self):
        row=["0"]*FIELDS
        row[0]="005930"; row[1]="101010"; row[2]="80000"; row[12]="100"
        row[13]="10000"; row[33]="20261203"
        msg="0|H0STCNT0|2|"+"^".join(row+row)
        self.assertEqual(len(parse_ticks(msg)),2)
        self.assertEqual(parse_ticks(msg)[0]["volume"],100)
        self.assertEqual(parse_ticks(msg[:-5]),[])
    def test_rank_movers(self):
        groups={"growth":[dict(code="a",name="A"),dict(code="b",name="B")]}
        delta={"a":dict(seconds=10,volume=100,amount=100,ratio=2),
               "b":dict(seconds=20,volume=500,amount=50,ratio=3)}
        r=rank_movers(groups,delta)
        self.assertEqual([x["code"] for x in r],["a","b"])
        self.assertEqual(r[1]["volume_speed"],250)
        self.assertEqual(list(candidates(groups,limit=2,movers=[r[1]])),["b","a"])
    def test_window(self):
        tick=dict(price=100,volume=60,pct=1,strength=120,trade_time="101010")
        r=metrics([(35,tick),(95,tick)],100,0,10)
        self.assertEqual(r["amount"],6000)
        self.assertEqual(r["ratio"],6)
        self.assertIsNone(metrics([(95,tick)],100,95,10))
        self.assertIsNone(metrics([(95,tick)],100,85,10)["ratio"])
    def test_delta(self):
        a=dict(volume=5,amount=100); b=dict(volume=10,amount=200)
        self.assertEqual(snapshot_delta(a,b,15)["amount"],100)
        self.assertIsNone(snapshot_delta(b,a,15))
        self.assertIsNone(snapshot_delta(a,b,100))

if __name__=="__main__": unittest.main()
