"""Validate the AI contract using a real browser submission aggregate and output fixtures."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

from jsonschema import Draft202012Validator


CONTRACTS = Path(__file__).resolve().parents[1] / 'docs' / 'W2' / 'contracts'


def load_validator(name):
    schema = json.loads((CONTRACTS / name).read_text(encoding='utf-8'))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('aggregate', type=Path, help='ai-input-from-real-submission.json from Chrome verification')
    args = parser.parse_args()
    aggregate = json.loads(args.aggregate.read_text(encoding='utf-8'))
    evidence = aggregate['internalReferences']
    model_input = aggregate['modelInputExample']
    input_validator = load_validator('ai-model-input-v1.schema.json')
    output_validator = load_validator('ai-model-output-v1.schema.json')
    input_validator.validate(model_input)
    assert model_input['attempt']['verdict'] == 'WA'
    assert [item['verdict'] for item in model_input['history']][-2:] == ['WA', 'AC']
    assert not input_validator.is_valid({**model_input, 'submissionId': evidence['submissionId']})
    unavailable = deepcopy(model_input)
    unavailable['attempt']['verdict'] = 'SYSTEM_ERROR'
    assert not input_validator.is_valid(unavailable)
    private_report = deepcopy(model_input)
    private_report['attempt']['visibleFeedback'][0]['expectedOutput'] = 'internal field fixture'
    assert not input_validator.is_valid(private_report)

    # This fixture tests the contract. There is no model execution in this check.
    knowledge = model_input['problem']['knowledgePoints'][0]['ref']
    model_output = {
        'schemaVersion': '1.0',
        'hypotheses': [{'summary': '检查输出计算', 'evidenceRefs': ['sample-1'], 'verification': '对照公开样例'}],
        'knowledgeSummaries': [{'knowledgeRef': knowledge, 'summary': '复习输入与输出'}],
        'practiceFocus': [{'knowledgeRef': knowledge, 'reason': '用同知识点练习核对输出'}],
    }
    output_validator.validate(model_output)
    assert not output_validator.is_valid({**model_output, 'recommendations': [{'problemId': 1}]})
    print(f"PASS real WA→AC aggregate submission={evidence['submissionId']} and Draft 2020-12 contracts")
    print('PASS input rejects internal references, unexpected diagnostic fields and SYSTEM_ERROR')
    print('PASS output fixture rejects direct problem IDs; no model was called')


if __name__ == '__main__':
    main()
