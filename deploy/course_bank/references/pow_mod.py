import sys

base, exponent, modulus = map(int, sys.stdin.read().split())
result = 1 % modulus
base %= modulus
while exponent:
    if exponent & 1:
        result = result * base % modulus
    base = base * base % modulus
    exponent >>= 1
print(result)
