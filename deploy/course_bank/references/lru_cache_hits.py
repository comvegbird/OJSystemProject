import sys
from collections import OrderedDict

data = list(map(int, sys.stdin.buffer.read().split()))
capacity, q = data[0], data[1]
accesses = data[2:2 + q]
cache = OrderedDict()
hits = 0
for key in accesses:
    if key in cache:
        hits += 1
        cache.move_to_end(key)
    else:
        cache[key] = True
        if len(cache) > capacity:
            cache.popitem(last=False)
print(hits)
