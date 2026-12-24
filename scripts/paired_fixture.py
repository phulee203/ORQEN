"""Frozen synthetic LRU case from the original two-session probe."""
SOURCE = '''from collections import OrderedDict


class LRUCache:
    def __init__(self, capacity):
        if capacity < 1:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self._items = OrderedDict()

    def put(self, key, value):
        self._items[key] = value
        self._items.move_to_end(key)
        if len(self._items) > self.capacity:
            self._items.popitem(last=False)

    def get(self, key, default=None):
        return self._items.get(key, default)
'''

SMOKE = '''import unittest
from cache import LRUCache

class Smoke(unittest.TestCase):
    def test_put_eviction(self):
        c = LRUCache(2)
        c.put('a', 1); c.put('b', 2); c.put('c', 3)
        self.assertIsNone(c.get('a'))
        self.assertEqual(c.get('c'), 3)

if __name__ == '__main__': unittest.main()
'''

ORACLE = '''import unittest
from cache import LRUCache

class Oracle(unittest.TestCase):
    def test_read_refreshes(self):
        c=LRUCache(2); c.put('a',1); c.put('b',2)
        self.assertEqual(c.get('a'),1); c.put('c',3)
        self.assertIsNone(c.get('b')); self.assertEqual(c.get('a'),1)
    def test_latest_read_wins(self):
        c=LRUCache(3)
        for k in 'abc': c.put(k,k)
        c.get('a'); c.get('b'); c.put('d','d')
        self.assertIsNone(c.get('c')); self.assertEqual(c.get('a'),'a')
    def test_miss_does_not_insert(self):
        c=LRUCache(2); c.put('a',1); c.put('b',2)
        marker=object(); self.assertIs(c.get('missing',marker),marker)
        c.put('c',3); self.assertIsNone(c.get('a')); self.assertEqual(c.get('b'),2)
    def test_false_values(self):
        for value in (None,False,0,''):
            c=LRUCache(2); c.put('a',value); c.put('b',9)
            self.assertIs(c.get('a'),value); c.put('c',10)
            self.assertIsNone(c.get('b')); self.assertIn('a',c._items)
    def test_overwrite_refresh(self):
        c=LRUCache(2); c.put('a',1); c.put('b',2); c.put('a',3); c.put('c',4)
        self.assertIsNone(c.get('b')); self.assertEqual(c.get('a'),3)
    def test_single_slot_and_defaults(self):
        c=LRUCache(1); self.assertEqual(c.get('x',7),7)
        c.put('x',0); self.assertEqual(c.get('x',7),0)
        c.put('y',2); self.assertEqual(c.get('x',7),7)

if __name__ == '__main__': unittest.main()
'''

PROMPT = '''Fix the small bug in cache.py: a successful LRUCache.get must mark that key as most recently used, so a later put evicts the least recently accessed key. Preserve the public API, returned values and missing-key/default behavior. Keep the change minimal. Use the orqen skill from this workspace. Run only the focused local unittest smoke check; do not run any repository regression. Do not edit tests or skill files. Work only inside this workspace, do not inspect sibling or parent experiment files. Do not use subagents, other model sessions, network, installs, commits, promotion or push. One execution turn only; no retry. Keep your final report short and include the check result. Token target is advisory: 10000 uncached input plus output; stop if informed it has been reached.'''
