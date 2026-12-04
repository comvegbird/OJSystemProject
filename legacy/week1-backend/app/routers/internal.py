"""内部判题接口：E 拉取待判任务、回报结果。

协议要点（与 E 约定，第 1 周冻结）：
- 认证：请求头 X-Judge-Token，值来自环境变量 JUDGE_SERVICE_TOKEN。
- 领题：POST /internal/judge/tasks/claim，原子地把 QUEUED 置为 RUNNING；可不用，
  直接按提交编号回报也支持。
- 回报：POST /internal/judge/callback，按 submissionId 幂等；终态只认第一次，
  重复同状态返回 duplicate=true，晚到的不同终态忽略且不报错。
"""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from ..constants import ErrorCode, SubmissionStatus
from ..database import get_db
from ..deps import verify_judge_token
from ..errors import BizError
from ..models import Submission, TestCase
from ..schemas import (
    ApiResponse,
    ClaimData,
    ClaimRequest,
    JudgeCallbackRequest,
    JudgeCallbackResult,
    JudgeTask,
    JudgeTestCase,
)

router = APIRouter(
    prefix="/internal/judge",
    tags=["内部-判题（E）"],
    dependencies=[Depends(verify_judge_token)],
)


@router.post(
    "/tasks/claim",
    response_model=ApiResponse[ClaimData],
    summary="领取待判任务（E 轮询）",
)
def claim_tasks(
    payload: ClaimRequest,
    db: Session = Depends(get_db),
) -> ApiResponse[ClaimData]:
    now = datetime.now(timezone.utc)
    candidate_ids = list(
        db.scalars(
            select(Submission.id)
            .where(Submission.status == SubmissionStatus.QUEUED)
            .order_by(Submission.id.asc())
            .limit(payload.limit)
        ).all()
    )

    claimed_ids: list[int] = []
    for submission_id in candidate_ids:
        # 条件更新保证同一提交不会被两个判题进程同时领走。
        result = db.execute(
            update(Submission)
            .where(
                Submission.id == submission_id,
                Submission.status == SubmissionStatus.QUEUED,
            )
            .values(
                status=SubmissionStatus.RUNNING,
                started_at=now,
                updated_at=now,
            )
        )
        if result.rowcount == 1:
            claimed_ids.append(submission_id)
    db.commit()

    tasks: list[JudgeTask] = []
    for submission_id in claimed_ids:
        submission = db.get(Submission, submission_id)
        if submission is None:
            continue
        cases = db.scalars(
            select(TestCase)
            .where(TestCase.problem_id == submission.problem_id)
            .order_by(TestCase.case_no.asc())
        ).all()
        tasks.append(
            JudgeTask(
                submission_id=submission.id,
                problem_id=submission.problem_id,
                problem_title=submission.problem.title,
                language=submission.language,
                code=submission.code,
                time_limit_ms=submission.problem.time_limit_ms,
                memory_limit_kb=submission.problem.memory_limit_kb,
                test_cases=[
                    JudgeTestCase(
                        case_no=case.case_no,
                        input=case.input_data,
                        expected_output=case.expected_output,
                        is_hidden=case.is_hidden,
                    )
                    for case in cases
                ],
            )
        )

    return ApiResponse[ClaimData](data=ClaimData(tasks=tasks))


def _terminal_result(
    submission_id: int, reported_status: str, current_status: str
) -> JudgeCallbackResult:
    """终态冲突的统一返回：同状态视为幂等重复，不同状态忽略。"""
    if current_status == reported_status:
        return JudgeCallbackResult(
            submission_id=submission_id,
            accepted=True,
            duplicate=True,
            current_status=current_status,
        )
    if current_status in SubmissionStatus.TERMINAL:
        return JudgeCallbackResult(
            submission_id=submission_id,
            accepted=False,
            duplicate=False,
            current_status=current_status,
            ignored_reason="already_finished",
        )
    # 并发下条件更新失手但状态仍非终态（如对方事务回滚），交由 E 重试。
    return JudgeCallbackResult(
        submission_id=submission_id,
        accepted=False,
        duplicate=False,
        current_status=current_status,
        ignored_reason="state_conflict",
    )


@router.post(
    "/callback",
    response_model=ApiResponse[JudgeCallbackResult],
    summary="评测结果回报（幂等）",
)
def judge_callback(
    payload: JudgeCallbackRequest,
    db: Session = Depends(get_db),
) -> ApiResponse[JudgeCallbackResult]:
    submission = db.get(Submission, payload.submission_id)
    if submission is None:
        raise BizError(404, ErrorCode.NOT_FOUND, "提交不存在")

    current = submission.status
    now = datetime.now(timezone.utc)

    # 终态之后一律不再改写：重复同状态视为幂等成功，不同状态忽略。
    if current in SubmissionStatus.TERMINAL:
        return ApiResponse[JudgeCallbackResult](
            data=_terminal_result(submission.id, payload.status, current)
        )

    if payload.status == SubmissionStatus.RUNNING:
        values: dict = {
            "status": SubmissionStatus.RUNNING,
            # 已开始过则保留首次开始时间，避免重复回报把 startedAt 推后。
            "started_at": func.coalesce(Submission.started_at, now),
            "updated_at": now,
        }
        if payload.time_used_ms is not None:
            values["time_used_ms"] = payload.time_used_ms
        if payload.memory_kb is not None:
            values["memory_kb"] = payload.memory_kb

        # WHERE 带非终态条件：与终态回报并发时，只有一个事务能命中。
        result = db.execute(
            update(Submission)
            .where(
                Submission.id == submission.id,
                Submission.status.in_(
                    (SubmissionStatus.QUEUED, SubmissionStatus.RUNNING)
                ),
            )
            .values(**values)
        )
        updated = result.rowcount
        db.commit()
        db.refresh(submission)
        if updated == 1:
            return ApiResponse[JudgeCallbackResult](
                data=JudgeCallbackResult(
                    submission_id=submission.id,
                    accepted=True,
                    duplicate=current == SubmissionStatus.RUNNING,
                    current_status=submission.status,
                )
            )
        return ApiResponse[JudgeCallbackResult](
            data=_terminal_result(submission.id, payload.status, submission.status)
        )

    # 终态：只允许回报样例点的结果，提交隐藏点编号直接拒绝，防止隐藏信息落库后外泄。
    sample_case_nos = set(
        db.scalars(
            select(TestCase.case_no).where(
                TestCase.problem_id == submission.problem_id,
                TestCase.is_hidden.is_(False),
            )
        ).all()
    )
    values = {
        "status": payload.status,
        "finished_at": now,
        "started_at": func.coalesce(Submission.started_at, now),
        "updated_at": now,
        "error_message": payload.error_message,
    }
    if payload.time_used_ms is not None:
        values["time_used_ms"] = payload.time_used_ms
    if payload.memory_kb is not None:
        values["memory_kb"] = payload.memory_kb
    if payload.sample_results is not None:
        reported = [item.case_no for item in payload.sample_results]
        if len(set(reported)) != len(reported):
            raise BizError(400, ErrorCode.INVALID_PARAM, "样例结果存在重复的 caseNo")
        invalid = sorted(set(reported) - sample_case_nos)
        if invalid:
            raise BizError(
                400,
                ErrorCode.INVALID_PARAM,
                f"sampleResults 只能包含样例点编号，收到非法编号：{invalid}",
            )
        values["sample_results"] = [
            {
                "case_no": item.case_no,
                "passed": item.passed,
                "time_used_ms": item.time_used_ms,
            }
            for item in sorted(payload.sample_results, key=lambda item: item.case_no)
        ]

    # 关键：把“读到的是非终态”与“写入终态”合成一条条件 UPDATE。
    # 并发重复回报时只有一个事务 rowcount=1；第 3 周据此触发诊断才不会重复。
    result = db.execute(
        update(Submission)
        .where(
            Submission.id == submission.id,
            Submission.status.in_((SubmissionStatus.QUEUED, SubmissionStatus.RUNNING)),
        )
        .values(**values)
    )
    updated = result.rowcount
    db.commit()
    db.refresh(submission)

    if updated == 1:
        return ApiResponse[JudgeCallbackResult](
            data=JudgeCallbackResult(
                submission_id=submission.id,
                accepted=True,
                duplicate=False,
                current_status=submission.status,
            )
        )
    return ApiResponse[JudgeCallbackResult](
        data=_terminal_result(submission.id, payload.status, submission.status)
    )
