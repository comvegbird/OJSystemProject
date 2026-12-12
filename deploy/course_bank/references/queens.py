import sys

n = int(sys.stdin.buffer.readline())
mask = (1 << n) - 1

def search(columns, left, right):
    if columns == mask:
        return 1
    available = mask & ~(columns | left | right)
    result = 0
    while available:
        bit = available & -available
        available -= bit
        result += search(columns | bit, ((left | bit) << 1) & mask, (right | bit) >> 1)
    return result

print(search(0, 0, 0))
