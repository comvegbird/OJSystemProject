import io
import json
import os
import tarfile
import threading
import time
from datetime import datetime, timezone

import docker
import pika
import requests

BACKEND = os.getenv("BACKEND_URL", "http://backend:8080/api")
JUDGE_TOKEN = os.getenv("JUDGE_SERVICE_TOKEN", "oj-dev-judge-token")
HEADERS = {"X-Judge-Token": JUDGE_TOKEN, "Content-Type": "application/json"}


def api(method, path, **kwargs):
    response = requests.request(method, BACKEND + path, headers=HEADERS, timeout=10, **kwargs)
    response.raise_for_status()
    return response.json()["data"]


def put_file(container, name, content):
    data = content.encode("utf-8")
    archive = io.BytesIO()
    with tarfile.open(fileobj=archive, mode="w") as tar:
        info = tarfile.TarInfo(name)
        info.size = len(data)
        tar.addfile(info, io.BytesIO(data))
    archive.seek(0)
    container.put_archive("/tmp", archive)


def execute_case(client, code, case, time_limit_ms, memory_limit_kb):
    container = client.containers.run(
        "python:3.12-slim",
        command="sleep 300",
        detach=True,
        stdin_open=True,
        tty=True,
        network_mode="none",
        mem_limit=f"{memory_limit_kb}k",
        nano_cpus=1_000_000_000,
        pids_limit=64,
        cap_drop=["ALL"],
        security_opt=["no-new-privileges"],
    )
    try:
        container.start()
        put_file(container, "main.py", code)
        put_file(container, "input.txt", case["input"])
        seconds = max(1, int(time_limit_ms / 1000) + 1)
        started = time.monotonic()
        result = container.exec_run(f"sh -c 'timeout --signal=KILL {seconds}s python /tmp/main.py < /tmp/input.txt'")
        elapsed = int((time.monotonic() - started) * 1000)
        output = result.output.decode("utf-8", errors="replace").strip()
        print(f"case={case['caseNo']} exit={result.exit_code} elapsed={elapsed} output={output!r} expected={case['expectedOutput'].strip()!r}", flush=True)
        if result.exit_code == 124:
            return "TLE", elapsed, output
        if result.exit_code != 0:
            return "RE", elapsed, output
        expected = case["expectedOutput"].strip()
        return ("AC" if output == expected else "WA"), elapsed, output
    except Exception as exc:
        return "SYSTEM_ERROR", 0, str(exc)
    finally:
        try:
            container.remove(force=True)
        except Exception:
            pass


def heartbeat_loop(stop, job_id, token):
    while not stop.is_set():
        try:
            api("POST", f"/internal/judge/jobs/{job_id}/heartbeat", json={"executionToken": token})
        except Exception:
            pass
        stop.wait(60)


def handle_message(channel, method, properties, body):
    stop = threading.Event()
    try:
        message = json.loads(body)
        job_id = message["jobId"]
        submission_id = message["submissionId"]
        started = api("POST", f"/internal/judge/jobs/{job_id}/start")
        token = started["executionToken"]
        threading.Thread(target=heartbeat_loop, args=(stop, job_id, token), daemon=True).start()

        task = api("GET", f"/internal/judge/jobs/{job_id}")
        client = docker.from_env()
        final_status = "AC"
        max_time = 0
        sample_results = []
        diagnostics_cases = []

        for case in task["testCases"]:
            status, elapsed, output = execute_case(
                client, task["code"], case, task["timeLimitMs"], task["memoryLimitKb"]
            )
            max_time = max(max_time, elapsed)
            if status != "AC":
                final_status = status
            if not case["isHidden"]:
                sample_results.append({"caseNo": case["caseNo"], "passed": status == "AC", "timeUsedMs": elapsed})
            diagnostics_cases.append({
                "caseId": case["caseNo"], "status": status, "executionTimeMs": elapsed,
                "publicOutput": output[:500] if not case["isHidden"] else None,
            })
            if final_status != "AC":
                break

        payload = {
            "jobId": job_id,
            "executionToken": token,
            "status": final_status,
            "timeUsedMs": max_time,
            "memoryKb": 0,
            "sampleResults": json.dumps(sample_results, ensure_ascii=False),
            "errorMessage": None if final_status == "AC" else f"Judge result: {final_status}",
            "diagnostics": json.dumps({
                "errorType": None if final_status == "AC" else final_status,
                "publicErrorMessage": None if final_status == "AC" else f" Judge result: {final_status}",
                "testCases": diagnostics_cases,
            }, ensure_ascii=False),
        }
        api("POST", f"/internal/judge/jobs/{job_id}/result", json=payload)
        channel.basic_ack(delivery_tag=method.delivery_tag)
    except Exception as exc:
        print("Judge failed:", exc, flush=True)
        channel.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
    finally:
        stop.set()


def main():
    parameters = pika.ConnectionParameters(
        host=os.getenv("RABBITMQ_HOST", "rabbitmq"),
        port=int(os.getenv("RABBITMQ_PORT", "5672")),
        credentials=pika.PlainCredentials(
            os.getenv("RABBITMQ_USERNAME", "oj"),
            os.getenv("RABBITMQ_PASSWORD", "ojpass"),
        ),
        heartbeat=60,
    )
    connection = pika.BlockingConnection(parameters)
    channel = connection.channel()
    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue="oj.judge.queue", on_message_callback=handle_message)
    print("Judge worker ready", flush=True)
    channel.start_consuming()


if __name__ == "__main__":
    main()
