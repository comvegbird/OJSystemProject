import sys

text = sys.stdin.read().strip()
stack = [0]
for char in text:
    if char == '(':
        stack.append(0)
    else:
        value = stack.pop()
        score = 1 if value == 0 else 2 * value
        stack[-1] += score
print(stack[0])
