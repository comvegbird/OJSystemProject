"""Local OpenAI-compatible fixture. Logs only test scenario labels."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Model(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        if self.path != "/chat/completions":
            self.send_error(404)
            return
        request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        payload = json.loads(request["messages"][1]["content"])
        if "results" in payload:
            assert "Authorization" not in self.headers
            assert set(payload) == {"statement", "title", "results"}
            assert all(set(row) == {"status", "attempts", "students"} for row in payload["results"])
            self.respond({"methods": [{"name": "直接计算", "idea": "读取两个整数并输出其和。",
                                       "complexity": "固定字长下时间与空间均为 O(1)"}],
                          "advice": "用负数和零验证读入与输出。"})
            return
        context = payload["analysisInput"]
        attempt = context["attempt"]
        assert "Authorization" not in self.headers
        assert request["response_format"] == {"type": "json_object"}
        assert set(context) == {"problem", "attempt", "history"}
        assert set(attempt) == {"language", "code", "verdict", "visibleFeedback"}
        assert all(set(row) <= {"caseId", "status", "executionTimeMs"} for row in attempt["visibleFeedback"])
        assert set(payload) <= {"analysisInput", "correction", "practiceCandidates"}
        assert all(set(row) == {"ref", "title", "difficulty", "knowledgeRefs"} for row in payload["practiceCandidates"])
        assert all(hidden not in request["messages"][1]["content"]
                   for hidden in ("HIDDEN_SAMPLE_SENTINEL", "submissionId", "student1", "jobId"))
        if "MODEL_FAILURE_TEST" in attempt["code"]:
            print("MOCK_RESULT upstream_503")
            self.send_error(503)
            return
        candidates = payload["practiceCandidates"]
        knowledge = context["problem"]["knowledgePoints"]
        refs = ["attempt"]
        if context["problem"]["publicSamples"]:
            refs.append(f"sample-{context['problem']['publicSamples'][0]['caseNo']}")
        recommendations = [{"candidateRef": candidates[0]["ref"], "reason": "复习读取整数与计算结果。"}] if candidates else []
        if "MODEL_INVALID_TEST" in attempt["code"]:
            recommendations = [{"candidateRef": "candidate-8", "reason": "故意返回未授权候选。"}]
        result = {
            "analysis": {
                "schemaVersion": "1.0",
                "hypotheses": [{"summary": "可能固定输出了常数，未按题意计算。",
                                "evidenceRefs": refs, "verification": "用公开样例核对读取和输出。"}],
                "knowledgeSummaries": [{"knowledgeRef": row["ref"], "summary": "复习输入格式和整数运算。"}
                                       for row in knowledge[:1]],
                "practiceFocus": [{"knowledgeRef": row["ref"], "reason": "尝试修改样例验证边界。"}
                                  for row in knowledge[:1]],
            },
            "recommendations": recommendations,
        }
        self.respond(result)

    def respond(self, result):
        response = json.dumps({
            "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(result, ensure_ascii=False)}}],
            "usage": {"prompt_tokens": 310, "prompt_cache_hit_tokens": 0, "completion_tokens": 95},
        }).encode()
        print("MOCK_RESULT completed")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()
        self.wfile.write(response)


ThreadingHTTPServer(("0.0.0.0", 8000), Model).serve_forever()
