import json

ROOT = '/home/hhl/oj-work/deploy/course_bank'
from knowledge import PROBLEM_KP, KNOWLEDGE_POINTS

names = {code: name for code, name, _ in KNOWLEDGE_POINTS}
bank = json.load(open(ROOT + '/generated/bank.json', encoding='utf-8'))
by_id = {index + 3: row for index, row in enumerate(bank)}
samples = json.load(open(ROOT + '/generated/ai-samples.json', encoding='utf-8'))
fixed = 0
for sample in samples:
    problem_id = int(sample['problemKey'][1:])
    row = by_id.get(problem_id)
    if not row:
        continue
    sample['problemTitle'] = row['title']
    sample['split'] = sample.get('split') or None
    sample['gold']['knowledgePoints'] = [names[code] for code in PROBLEM_KP[row['key']]]
    fixed += 1
json.dump(samples, open(ROOT + '/generated/ai-samples.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=2)
print('fixed', fixed)
