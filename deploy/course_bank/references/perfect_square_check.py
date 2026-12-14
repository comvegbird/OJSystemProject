import math
import sys

n = int(sys.stdin.read().split()[0])
root = math.isqrt(n)
print(1 if root * root == n else 0)
