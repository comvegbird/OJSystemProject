package com.oj.mapper;

import com.oj.ai.MistakeDtos.Candidate;
import com.oj.ai.MistakeDtos.Knowledge;
import com.oj.entity.Submission;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Select;

import java.time.LocalDateTime;
import java.util.List;

@Mapper
public interface MistakeMapper {
    String FAILURES = "('WA','TLE','MLE','RE','CE')";
    String TERMINAL = "('AC','WA','TLE','MLE','RE','CE')";
    String CLASS_ASSIGNMENT = """
            SELECT MIN(a.id)
            FROM assignment_problem ap
            JOIN assignment a ON a.id = ap.assignment_id AND a.status IN ('PUBLISHED','CLOSED')
            JOIN class_student cs ON cs.class_id = a.class_id AND cs.student_id = #{userId}
            WHERE ap.problem_id = p.id
            """;
    String VISIBLE = "(p.visibility = 'public' OR (p.visibility = 'class' AND (" + CLASS_ASSIGNMENT + ") IS NOT NULL))";
    String ASSIGNMENT_ID = "CASE WHEN p.visibility = 'class' THEN (" + CLASS_ASSIGNMENT + ") END";
    // 错题从提交记录实时汇总。同一题按时间倒序排列，时间相同时用提交 ID 区分先后。
    String TIMELINE = """
            WITH ranked AS (
                SELECT s.id, s.problem_id, s.status, s.created_at,
                       ROW_NUMBER() OVER (PARTITION BY s.problem_id ORDER BY s.created_at DESC, s.id DESC) AS position_no,
                       SUM(s.status IN
            """ + FAILURES + """
                       ) OVER (PARTITION BY s.problem_id) AS failed_count
                FROM submission s
                WHERE s.user_id = #{userId} AND s.status IN
            """ + TERMINAL + """
                <if test="problemId != null">AND s.problem_id = #{problemId}</if>
            )
            """;
    // 只看最近一次有效判题结果，订正后再次失败会重新变为待订正。
    String STATE = "CASE WHEN r.status = 'AC' THEN 'CORRECTED' ELSE 'OPEN' END";
    String RANKED = """
            WITH ranked AS (
                SELECT s.id, s.problem_id, s.status, s.created_at,
                       ROW_NUMBER() OVER (PARTITION BY s.problem_id ORDER BY s.created_at DESC, s.id DESC) AS position_no,
                       SUM(s.status IN
            """ + FAILURES + """
                       ) OVER (PARTITION BY s.problem_id) AS failed_count
                FROM submission s
                WHERE s.user_id = #{userId} AND s.status IN
            """ + TERMINAL + """
            )
            """;
    // 每题只保留最新一行且历史上至少失败过一次。错误类型匹配整个提交历史，因此已订正的题也能命中。
    String FILTER = """
            FROM ranked r JOIN problem p ON p.id = r.problem_id
            WHERE r.position_no = 1 AND r.failed_count > 0 AND
            """ + VISIBLE + """
            <if test="state != null">AND (""" + STATE + """
            ) = #{state}</if>
            <if test="verdict != null">
                AND EXISTS (SELECT 1 FROM submission sf
                            WHERE sf.user_id = #{userId} AND sf.problem_id = p.id AND sf.status = #{verdict})
            </if>
            <if test="knowledgePointId != null">
                AND EXISTS (SELECT 1 FROM problem_knowledge_point pk
                            WHERE pk.problem_id = p.id AND pk.knowledge_point_id = #{knowledgePointId})
            </if>
            """;

    record Row(Long problemId, String title, Long assignmentId, String state, Long latestAttemptId,
               Long failedCount, LocalDateTime lastAttemptAt) {}
    record TimelineEntry(Long id, Long assignmentId, String status, Boolean practice, LocalDateTime createdAt,
                         Integer timeUsedMs, Integer memoryKb, String analysisState) {}
    record VerdictRow(String status, Long total) {}
    record DayRow(String day, Long accepted, Long failed) {}
    record KnowledgeRow(Long id, String title, Long mistakes, Long openCount, Long correctedCount, Long failures) {}

    @Select("<script>" + TIMELINE + " SELECT p.id, p.title, " + ASSIGNMENT_ID
            + " AS assignment_id, " + STATE + ", r.id AS latest_attempt_id, r.failed_count, r.created_at " + FILTER
            + " ORDER BY r.created_at DESC, r.id DESC LIMIT #{limit} OFFSET #{offset}</script>")
    List<Row> mistakes(long userId, Long problemId, String state, String verdict, Long knowledgePointId, int limit, long offset);

    @Select("<script>" + TIMELINE + " SELECT COUNT(*) " + FILTER + "</script>")
    long mistakeCount(long userId, Long problemId, String state, String verdict, Long knowledgePointId);

    @Select("""
            SELECT kp.id, kp.title FROM problem_knowledge_point pk
            JOIN knowledge_point kp ON kp.id = pk.knowledge_point_id
            WHERE pk.problem_id = #{problemId} ORDER BY kp.id
            """)
    List<Knowledge> knowledge(long problemId);

    @Select("""
            SELECT DISTINCT kp.id, kp.title FROM submission s
            JOIN problem p ON p.id = s.problem_id
            JOIN problem_knowledge_point pk ON pk.problem_id = p.id
            JOIN knowledge_point kp ON kp.id = pk.knowledge_point_id
            WHERE s.user_id = #{userId} AND s.status IN
            """ + FAILURES + " AND " + VISIBLE + " ORDER BY kp.title, kp.id")
    List<Knowledge> knowledgeFilters(long userId);

    @Select("SELECT " + ASSIGNMENT_ID + " FROM problem p WHERE p.id = #{problemId} AND p.visibility = 'class'")
    Long classAssignment(long userId, long problemId);

    @Select("""
            SELECT COUNT(*) FROM assignment_problem ap
            JOIN assignment a ON a.id = ap.assignment_id AND a.status IN ('PUBLISHED','CLOSED')
            JOIN class_student cs ON cs.class_id = a.class_id AND cs.student_id = #{userId}
            WHERE ap.problem_id = #{problemId} AND ap.assignment_id = #{assignmentId}
            """)
    int hasAssignment(long userId, long problemId, long assignmentId);

    @Select("""
            SELECT s.id, s.assignment_id, s.status, s.is_practice, s.created_at, s.time_used_ms, s.memory_kb,
                   (SELECT a.state FROM ai_mistake_analysis a WHERE a.submission_id = s.id
                    ORDER BY a.updated_at DESC, a.id DESC LIMIT 1)
            FROM submission s
            WHERE s.user_id = #{userId} AND s.problem_id = #{problemId} AND s.status IN
            """ + TERMINAL + """
            ORDER BY s.created_at DESC, s.id DESC LIMIT #{limit} OFFSET #{offset}
            """)
    List<TimelineEntry> timeline(long userId, long problemId, int limit, long offset);

    @Select("SELECT COUNT(*) FROM submission WHERE user_id = #{userId} AND problem_id = #{problemId} AND status IN " + TERMINAL)
    long timelineCount(long userId, long problemId);

    @Select("SELECT id FROM submission WHERE user_id = #{userId} AND problem_id = #{problemId} AND status IN "
            + FAILURES + " ORDER BY created_at DESC, id DESC LIMIT 1")
    Long latestFailure(long userId, long problemId);

    @Select("""
            SELECT * FROM submission
            WHERE user_id = #{userId} AND problem_id = #{problemId} AND status = 'AC'
              AND (created_at, id) > (#{createdAt}, #{id})
            ORDER BY created_at ASC, id ASC LIMIT 1
            """)
    Submission correction(long userId, long problemId, LocalDateTime createdAt, long id);

    // 候选题须共享知识点且难度相差不超过一级，优先推荐尚未通过的题。
    @Select("""
            SELECT p.id, p.title, p.difficulty,
            """ + ASSIGNMENT_ID + " FROM problem p WHERE " + VISIBLE + """
            AND p.id <> #{problemId} AND ABS(p.difficulty - #{difficulty}) <= 1
            AND EXISTS (
                SELECT 1 FROM problem_knowledge_point candidate
                JOIN problem_knowledge_point source ON source.knowledge_point_id = candidate.knowledge_point_id
                WHERE source.problem_id = #{problemId} AND candidate.problem_id = p.id
            )
            ORDER BY EXISTS(SELECT 1 FROM submission s
                            WHERE s.user_id = #{userId} AND s.problem_id = p.id AND s.status = 'AC'),
                     ABS(p.difficulty - #{difficulty}),
                     (SELECT COUNT(*) FROM submission s WHERE s.user_id = #{userId} AND s.problem_id = p.id),
                     p.id
            LIMIT 8
            """)
    List<Candidate> candidates(long userId, long problemId, int difficulty);

    @Select("""
            SELECT s.id, s.assignment_id, s.status, s.is_practice, s.created_at, s.time_used_ms, s.memory_kb, NULL
            FROM submission s
            WHERE s.user_id = #{userId} AND s.problem_id = #{problemId} AND s.assignment_id <=> #{assignmentId}
              AND s.created_at >= #{readyAt}
            ORDER BY s.created_at DESC, s.id DESC LIMIT 10
            """)
    List<TimelineEntry> feedback(long userId, long problemId, Long assignmentId, LocalDateTime readyAt);

    @Select("SELECT s.status, COUNT(*) AS total FROM submission s JOIN problem p ON p.id = s.problem_id"
            + " WHERE s.user_id = #{userId} AND s.status IN " + FAILURES + " AND " + VISIBLE
            + " GROUP BY s.status")
    List<VerdictRow> failureCounts(long userId);

    @Select("SELECT DATE_FORMAT(s.created_at, '%Y-%m-%d') AS day,"
            + " SUM(s.status = 'AC') AS accepted, SUM(s.status IN " + FAILURES + ") AS failed"
            + " FROM submission s JOIN problem p ON p.id = s.problem_id"
            + " WHERE s.user_id = #{userId} AND s.status IN " + TERMINAL + " AND " + VISIBLE
            + " AND s.created_at >= #{from}"
            + " GROUP BY DATE_FORMAT(s.created_at, '%Y-%m-%d') ORDER BY day")
    List<DayRow> dailyCounts(long userId, LocalDateTime from);

    @Select(RANKED + " SELECT kp.id, kp.title, COUNT(*) AS mistakes,"
            + " SUM(" + STATE + " = 'OPEN') AS openCount, SUM(" + STATE + " = 'CORRECTED') AS correctedCount,"
            + " SUM(r.failed_count) AS failures"
            + " FROM ranked r JOIN problem p ON p.id = r.problem_id"
            + " JOIN problem_knowledge_point pk ON pk.problem_id = p.id"
            + " JOIN knowledge_point kp ON kp.id = pk.knowledge_point_id"
            + " WHERE r.position_no = 1 AND r.failed_count > 0 AND " + VISIBLE
            + " GROUP BY kp.id, kp.title ORDER BY mistakes DESC, failures DESC, kp.id")
    List<KnowledgeRow> knowledgeStats(long userId);

    @Select("SELECT COUNT(*) FROM submission s JOIN problem p ON p.id = s.problem_id"
            + " WHERE s.user_id = #{userId} AND s.status IN " + TERMINAL + " AND " + VISIBLE)
    long submissionCount(long userId);
}
