import unittest
from itertools import combinations
from optimize import candidates, compare


def row(k, states):
    return {'trace_position':k,'disposition':'review' if 'review' in states else 'indeterminate' if states else 'no_flag_observed','issues':[{'rule':str(i),'state':s} for i,s in enumerate(states)]}

class OptimizationTests(unittest.TestCase):
    def setUp(self):
        self.items=list(candidates([row(1,['indeterminate']),row(2,['review']),row(3,['review','review']),row(4,[])]))
    def test_filter(self): self.assertEqual(len(self.items),3)
    def test_optimal(self):
        for k in range(4):
            best=max(sum(5*x['review_rules']+x['uncertain_rules'] for x in subset) for subset in combinations(self.items,k))
            self.assertEqual(compare(self.items,k)['weighted_optimal']['assumed_utility'],best)
    def test_zero(self): self.assertEqual(compare(self.items,0)['weighted_optimal']['pending'],3)
    def test_excess(self): self.assertEqual(compare(self.items,10)['weighted_optimal']['selected'],3)
    def test_duplicate(self):
        with self.assertRaises(ValueError): list(candidates([row(1,[]),row(1,[])]))
    def test_rule_dedup(self):
        r=row(1,['review']);r['issues']*=3
        self.assertEqual(list(candidates([r]))[0]['review_rules'],1)
    def test_bad_disposition(self):
        r=row(1,['review']);r['disposition']='no_flag_observed'
        with self.assertRaises(ValueError): list(candidates([r]))
    def test_negative(self):
        with self.assertRaises(ValueError): compare(self.items,-1)
    def test_empty(self): self.assertEqual(compare([],1)['weighted_optimal']['selected'],0)
