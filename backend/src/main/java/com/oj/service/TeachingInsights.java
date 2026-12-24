package com.oj.service;

import com.oj.service.AuthService.ApiException;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import java.util.List;
import java.util.Map;

@Service
@Transactional(readOnly = true)
public class TeachingInsights {
    private final JdbcClient db;
    private final TeachingService teaching;

    public TeachingInsights(JdbcClient db, TeachingService teaching) {
        this.db = db;
        this.teaching = teaching;
    }

    // The dashboard uses seven Beijing calendar days. Submission timestamps are stored in UTC.
    private static final String RECENT = """
        WITH recent AS (
          SELECT g.id classId,s.assignment_id aid,s.user_id uid,s.problem_id pid,s.status,
                 DATE(s.created_at + INTERVAL 8 HOUR) submittedDay
          FROM class_group g JOIN assignment a ON a.class_id=g.id AND a.status<>'DRAFT'
          JOIN submission s ON s.assignment_id=a.id AND s.is_practice=0
          JOIN assignment_problem ap ON ap.assignment_id=a.id AND ap.problem_id=s.problem_id
          JOIN class_student cs ON cs.class_id=g.id AND cs.student_id=s.user_id
          WHERE g.teacher_id=:teacher AND g.archived=0
            AND s.created_at>=:start AND s.created_at<=UTC_TIMESTAMP(3)
            AND (a.deadline IS NULL OR s.created_at<a.deadline)
        )
        """;

    public Map<String,Object> dashboard(long teacher) {
        var today=java.time.LocalDate.now(java.time.ZoneId.of("Asia/Shanghai"));
        var params=Map.of("teacher",teacher,"start",today.minusDays(6).atStartOfDay().minusHours(8));
        var daily=db.sql(RECENT+"""
            SELECT DATE_FORMAT(submittedDay,'%Y-%m-%d') dayKey, COUNT(*) attempts,
              SUM(status='AC') accepted, SUM(status IN ('AC','WA','TLE','MLE','RE','CE')) judged
            FROM recent GROUP BY submittedDay ORDER BY submittedDay
            """).params(params).query().listOfRows();
        var activity=db.sql(RECENT+"""
            SELECT g.id classId,COUNT(DISTINCT cs.student_id) students,COUNT(DISTINCT r.uid) active
            FROM class_group g LEFT JOIN class_student cs ON cs.class_id=g.id
            LEFT JOIN recent r ON r.classId=g.id AND r.uid=cs.student_id
            WHERE g.teacher_id=:teacher AND g.archived=0 GROUP BY g.id ORDER BY g.id
            """).params(params).query().listOfRows();
        var errors=db.sql(RECENT+"""
            SELECT r.pid problemId,p.title,COUNT(*) mistakes,COUNT(DISTINCT r.uid) affected,
              SUM(r.status='WA') wa,SUM(r.status='TLE') tle,SUM(r.status='MLE') mle,
              SUM(r.status='RE') runtimeErrors,SUM(r.status='CE') ce,MAX(r.aid) assignmentId
            FROM recent r JOIN problem p ON p.id=r.pid
            WHERE r.status IN ('WA','TLE','MLE','RE','CE')
            GROUP BY r.pid,p.title ORDER BY mistakes DESC,affected DESC,r.pid LIMIT 5
            """).params(params).query().listOfRows();
        var pending=db.sql("""
            SELECT a.id assignmentId,COUNT(*) waiting FROM class_group g JOIN assignment a ON a.class_id=g.id
            JOIN submission s ON s.assignment_id=a.id JOIN class_showcase x ON x.submission_id=s.id
            JOIN class_student cs ON cs.class_id=g.id AND cs.student_id=s.user_id
            WHERE g.teacher_id=:teacher AND g.archived=0 AND a.status<>'DRAFT' AND x.state='PENDING'
            GROUP BY a.id ORDER BY a.id DESC
            """).param("teacher",teacher).query().listOfRows();
        var students=db.sql("""
            SELECT COUNT(DISTINCT cs.student_id) FROM class_group g JOIN class_student cs ON cs.class_id=g.id
            WHERE g.teacher_id=:teacher AND g.archived=0
            """).param("teacher",teacher).query(Long.class).single();
        return Map.of("today",today.toString(),"daily",daily,"activity",activity,"errors",errors,
                      "pending",pending,"students",students);
    }

    // Same roster and deadline semantics as TeachingMapper.countAcceptedStudents.
    public List<Map<String,Object>> overview(long teacher) {
        // 先按学生统计每份作业通过的不同题数与实时得分，再与作业总题数比较。重复 AC 不能抵掉未通过的题或重复加分。
        return db.sql("""
            WITH tasks AS (
              SELECT a.id, a.class_id, a.title, a.deadline, a.status, a.created_at,
                     COUNT(ap.problem_id) total, COALESCE(SUM(ap.score), 0) totalScore
              FROM class_group g JOIN assignment a ON a.class_id=g.id
              LEFT JOIN assignment_problem ap ON ap.assignment_id=a.id
              WHERE g.teacher_id=:teacher GROUP BY a.id
            ), progress AS (
              SELECT s_ac.assignment_id AS id, s_ac.user_id,
                     COUNT(DISTINCT IF(s_ac.ac=1,s_ac.problem_id,NULL)) passed,
                     COALESCE(SUM(IF(s_ac.ac=1,s_ac.score,0)),0) earnedScore
              FROM (
                SELECT a.id AS assignment_id, s.user_id, ap.problem_id, ap.score, MAX(s.status='AC') AS ac
                FROM tasks a JOIN assignment_problem ap ON ap.assignment_id=a.id
                JOIN submission s ON s.assignment_id=a.id AND s.problem_id=ap.problem_id
                JOIN class_student cs ON cs.class_id=a.class_id AND cs.student_id=s.user_id
                WHERE s.is_practice=0 AND (a.deadline IS NULL OR s.created_at<a.deadline)
                GROUP BY a.id, s.user_id, ap.problem_id, ap.score
              ) s_ac
              GROUP BY s_ac.assignment_id, s_ac.user_id
            ), sizes AS (
              SELECT cs.class_id,COUNT(*) n FROM class_student cs JOIN class_group g ON g.id=cs.class_id
              WHERE g.teacher_id=:teacher GROUP BY cs.class_id
            )
            SELECT g.id classId,g.name className,g.course_id courseId,c.title courseName,COALESCE(sz.n,0) students,
                   a.id assignmentId,a.title,a.status,a.deadline,a.total,a.totalScore,
                   COUNT(p.user_id) attempted,
                   COALESCE(SUM(p.passed=a.total),0) completed,
                   CASE WHEN COALESCE(sz.n,0)>0 AND a.id IS NOT NULL
                        THEN ROUND(COALESCE(SUM(p.earnedScore),0)/sz.n,1) ELSE NULL END avgScore
            FROM class_group g JOIN course c ON c.id=g.course_id
            LEFT JOIN sizes sz ON sz.class_id=g.id LEFT JOIN tasks a ON a.class_id=g.id
            LEFT JOIN progress p ON p.id=a.id WHERE g.teacher_id=:teacher
            GROUP BY g.id,c.title,sz.n,a.id,a.title,a.status,a.deadline,a.total,a.totalScore,a.created_at
            ORDER BY a.created_at DESC,a.id DESC,g.id
            """).param("teacher",teacher).query().listOfRows();
    }

    public Map<String,Object> analytics(long teacher,long group,long course,String task) {
        // 同名作业可以跨班比较。先按班级和题目去重，再左连接统计结果，保留无人提交的题目。
        // 通过人数按学生去重，耗时和内存按每次 AC 统计，错误次数按每次失败的类型累计。
        List<Map<String,Object>> questions = db.sql("""
            WITH tasks AS (
              SELECT a.id,a.class_id,a.deadline
              FROM assignment a JOIN class_group g ON g.id=a.class_id
              WHERE g.teacher_id=:teacher AND a.status<>'DRAFT'
                AND (:gid=0 OR g.id=:gid) AND (:cid=0 OR g.course_id=:cid)
                AND (:task='' OR a.title=:task)
            ), selected AS (
              SELECT t.class_id,ap.problem_id,MIN(ap.sort_order) sort_order
              FROM tasks t JOIN assignment_problem ap ON ap.assignment_id=t.id
              GROUP BY t.class_id,ap.problem_id
            ), roster AS (
              SELECT g.id class_id,g.name,COUNT(cs.student_id) students
              FROM class_group g LEFT JOIN class_student cs ON cs.class_id=g.id
              WHERE g.teacher_id=:teacher AND (:gid=0 OR g.id=:gid) AND (:cid=0 OR g.course_id=:cid)
              GROUP BY g.id,g.name
            ), eligible AS (
              SELECT t.class_id,ap.problem_id,s.user_id,s.status,s.time_used_ms,s.memory_kb
              FROM tasks t JOIN assignment_problem ap ON ap.assignment_id=t.id
              JOIN submission s ON s.assignment_id=t.id AND s.problem_id=ap.problem_id
              JOIN class_student cs ON cs.class_id=t.class_id AND cs.student_id=s.user_id
              WHERE s.is_practice=0 AND (t.deadline IS NULL OR s.created_at<t.deadline)
            ), stats AS (
              SELECT class_id,problem_id,COUNT(DISTINCT IF(status='AC',user_id,NULL)) passed,
                AVG(IF(status='AC',time_used_ms,NULL)) avgMs,
                MIN(IF(status='AC',time_used_ms,NULL)) minMs,
                MAX(IF(status='AC',time_used_ms,NULL)) maxMs,
                STDDEV_POP(IF(status='AC',time_used_ms,NULL)) sdMs,
                AVG(IF(status='AC',memory_kb,NULL)) avgKb,
                MIN(IF(status='AC',memory_kb,NULL)) minKb,
                MAX(IF(status='AC',memory_kb,NULL)) maxKb,
                STDDEV_POP(IF(status='AC',memory_kb,NULL)) sdKb,
                SUM(status='WA') wa,SUM(status='TLE') tle,SUM(status='MLE') mle,
                SUM(status='RE') re,SUM(status='CE') ce
              FROM eligible GROUP BY class_id,problem_id
            )
            SELECT q.problem_id problemId,p.title problemTitle,q.sort_order sortOrder,
              q.class_id classId,r.name className,r.students,
              COALESCE(st.passed,0) passed,st.avgMs,st.minMs,st.maxMs,st.sdMs,
              st.avgKb,st.minKb,st.maxKb,st.sdKb,
              COALESCE(st.wa,0) wa,COALESCE(st.tle,0) tle,COALESCE(st.mle,0) mle,
              COALESCE(st.re,0) re,COALESCE(st.ce,0) ce
            FROM selected q JOIN problem p ON p.id=q.problem_id
              JOIN roster r ON r.class_id=q.class_id
              LEFT JOIN stats st ON st.class_id=q.class_id AND st.problem_id=q.problem_id
            ORDER BY q.sort_order,q.problem_id,q.class_id
            """).param("teacher",teacher).param("gid",group).param("cid",course).param("task",task)
                .query().listOfRows();
        // 趋势按提交次数统计，同一学生当天多次尝试都会计入。
        List<Map<String,Object>> trend = db.sql("""
            WITH tasks AS (
              SELECT a.id,a.class_id,a.deadline
              FROM assignment a JOIN class_group g ON g.id=a.class_id
              WHERE g.teacher_id=:teacher AND a.status<>'DRAFT'
                AND (:gid=0 OR g.id=:gid) AND (:cid=0 OR g.course_id=:cid)
                AND (:task='' OR a.title=:task)
            ), eligible AS (
              SELECT s.status,s.created_at
              FROM tasks t JOIN assignment_problem ap ON ap.assignment_id=t.id
              JOIN submission s ON s.assignment_id=t.id AND s.problem_id=ap.problem_id
              JOIN class_student cs ON cs.class_id=t.class_id AND cs.student_id=s.user_id
              WHERE s.is_practice=0 AND (t.deadline IS NULL OR s.created_at<t.deadline)
            )
            SELECT DATE_FORMAT(created_at + INTERVAL 8 HOUR,'%Y-%m-%d') day,COUNT(*) submissions,
              SUM(status='AC') accepted
            FROM eligible
            GROUP BY DATE_FORMAT(created_at + INTERVAL 8 HOUR,'%Y-%m-%d') ORDER BY day
            """).param("teacher",teacher).param("gid",group).param("cid",course).param("task",task)
                .query().listOfRows();
        List<Map<String,Object>> samples = db.sql("""
            WITH tasks AS (
              SELECT a.id,a.class_id,a.deadline
              FROM assignment a JOIN class_group g ON g.id=a.class_id
              WHERE g.teacher_id=:teacher AND a.status<>'DRAFT'
                AND (:gid=0 OR g.id=:gid) AND (:cid=0 OR g.course_id=:cid)
                AND (:task='' OR a.title=:task)
            ), eligible AS (
              SELECT t.class_id,ap.problem_id,s.time_used_ms ms,s.memory_kb kb
              FROM tasks t JOIN assignment_problem ap ON ap.assignment_id=t.id
              JOIN submission s ON s.assignment_id=t.id AND s.problem_id=ap.problem_id
              JOIN class_student cs ON cs.class_id=t.class_id AND cs.student_id=s.user_id
              WHERE s.is_practice=0 AND s.status='AC'
                AND (t.deadline IS NULL OR s.created_at<t.deadline)
                AND s.time_used_ms IS NOT NULL
            )
            SELECT problem_id problemId,class_id classId,ms,kb FROM eligible
            ORDER BY problem_id,class_id,ms
            """).param("teacher",teacher).param("gid",group).param("cid",course).param("task",task)
                .query().listOfRows();
        return Map.of("questions",questions,"trend",trend,"samples",samples);
    }

    public List<Map<String,Object>> attempts(long teacher,long assignment) {
        teaching.requireAssignmentManagement(assignment,teacher,"TEACHER");
        // 先按学生和题目给提交编号，再按语言汇总。换语言重试不会重新获得首次通过的机会。
        return db.sql("""
            WITH attempts AS (
              SELECT s.id,s.user_id,s.problem_id,s.status,s.language,s.time_used_ms,s.memory_kb,
                     ROW_NUMBER() OVER (PARTITION BY s.problem_id,s.user_id ORDER BY s.created_at,s.id) seq
              FROM submission s JOIN assignment a ON a.id=s.assignment_id
              JOIN class_student cs ON cs.class_id=a.class_id AND cs.student_id=s.user_id
              JOIN assignment_problem ap ON ap.assignment_id=a.id AND ap.problem_id=s.problem_id
              WHERE a.id=:id AND s.is_practice=0 AND (a.deadline IS NULL OR s.created_at<a.deadline)
            )
            SELECT problem_id problemId,user_id studentId,language,COUNT(*) tries,
              MAX(status='AC') passed, MAX(seq=1 AND status='AC') firstPass,
              SUM(status='WA') wa,SUM(status='TLE') tle,SUM(status='MLE') mle,
              SUM(status='RE') reCount,SUM(status='CE') ce,
              MIN(IF(status='AC',time_used_ms,NULL)) ms, MIN(IF(status='AC',memory_kb,NULL)) kb,
              SUBSTRING_INDEX(GROUP_CONCAT(IF(status='AC' AND time_used_ms IS NOT NULL,id,NULL)
                        ORDER BY time_used_ms,id),',',1) timeId,
              SUBSTRING_INDEX(GROUP_CONCAT(IF(status='AC' AND memory_kb IS NOT NULL,id,NULL)
                        ORDER BY memory_kb,id),',',1) memoryId
            FROM attempts GROUP BY problem_id,user_id,language ORDER BY problem_id,user_id
            """).param("id",assignment).query().listOfRows();
    }

    public List<Map<String,Object>> profile(long teacher,long group,long student) {
        if (teaching.listStudents(group,teacher,"TEACHER").stream().noneMatch(u->u.id()==student))
            throw new ApiException(404,"学生不在本班");
        return db.sql("""
            SELECT a.id,a.title,ap.problem_id problemId,ap.score,COUNT(s.id) tries,
              COALESCE(MAX(s.status='AC'),0) passed,
              (SELECT GROUP_CONCAT(DISTINCT k.title ORDER BY k.title SEPARATOR '、')
               FROM problem_knowledge_point pk JOIN knowledge_point k ON pk.knowledge_point_id=k.id
               JOIN chapter ch ON ch.id=k.chapter_id
               WHERE ch.course_id=g.course_id AND pk.problem_id=ap.problem_id) topics
            FROM assignment a JOIN class_group g ON g.id=a.class_id JOIN assignment_problem ap ON ap.assignment_id=a.id
            LEFT JOIN submission s ON s.assignment_id=a.id AND s.problem_id=ap.problem_id AND s.user_id=:student
              AND s.is_practice=0 AND (a.deadline IS NULL OR s.created_at<a.deadline)
            WHERE a.class_id=:groupId AND a.status<>'DRAFT'
            GROUP BY a.id,a.title,ap.problem_id,ap.score,g.course_id,ap.sort_order ORDER BY a.id DESC,ap.sort_order
            """).param("student",student).param("groupId",group).query().listOfRows();
    }

    public List<Map<String,Object>> board(long user,String role,long group,long course,String period) {
        if (group<0 || course<0 || (group!=0 && course!=0)) throw new ApiException(400,"请选择一个统计范围");
        if ((group!=0 || course!=0) && teaching.listClasses(user,role).stream()
                .noneMatch(c->group!=0 ? c.id()==group : c.courseId()==course))
            throw new ApiException(403,"无权访问该范围");
        int days = switch(period) {
            case "all" -> 0;
            case "week" -> 7;
            case "month" -> 30;
            default -> throw new ApiException(400,"统计周期无效");
        };
        // Whole-school practice only counts public problems. Class/course scopes also include
        // unassigned practice on public problems mapped to the relevant syllabus.
        // 先在所选范围的全部历史提交中编号，再筛选周期内的 AC，避免把本周首次通过当成首次尝试就通过。
        return db.sql("""
            WITH roster AS (
              SELECT DISTINCT cs.student_id uid,g.course_id FROM class_student cs JOIN class_group g ON g.id=cs.class_id
              WHERE (:gid=0 OR g.id=:gid) AND (:cid=0 OR g.course_id=:cid)
            ), eligible AS (
              SELECT s.id,s.user_id,s.problem_id,s.status,s.created_at,sc.reviewed_at,
                ROW_NUMBER() OVER (PARTITION BY s.user_id,s.problem_id ORDER BY s.created_at,s.id) seq
              FROM submission s JOIN problem p ON p.id=s.problem_id
              LEFT JOIN assignment a ON a.id=s.assignment_id LEFT JOIN class_group g ON g.id=a.class_id
              LEFT JOIN class_showcase sc ON sc.submission_id=s.id AND sc.state='APPROVED'
                AND a.deadline<=UTC_TIMESTAMP(3) AND EXISTS (SELECT 1 FROM class_student curr
                    WHERE curr.class_id=a.class_id AND curr.student_id=s.user_id)
              WHERE p.visibility<>'hidden' AND s.status NOT IN ('RUNNING','PENDING','SYSTEM_ERROR') AND (
                (:gid=0 AND :cid=0 AND p.visibility='public')
                OR ((:gid<>0 OR :cid<>0) AND EXISTS (
                  SELECT 1 FROM roster r WHERE r.uid=s.user_id AND (
                    (g.course_id=r.course_id AND (:gid=0 OR g.id=:gid))
                    OR (s.assignment_id IS NULL AND p.visibility='public' AND EXISTS (
                       SELECT 1 FROM problem_knowledge_point pk JOIN knowledge_point k ON k.id=pk.knowledge_point_id
                       JOIN chapter ch ON ch.id=k.chapter_id WHERE pk.problem_id=p.id AND ch.course_id=r.course_id
                    ))
                  )
                ))
              )
            )
            SELECT IF(:gid=0, CONCAT(LEFT(u.display_name,1),'同学 · ',LEFT(SHA2(CONCAT('oj-board-',u.id),256),4)),u.display_name) nickname,
              u.id=:me mine, COUNT(DISTINCT IF(e.created_at>=:since,e.problem_id,NULL)) solved,
              COUNT(DISTINCT IF(e.created_at>=:since AND e.seq=1,e.problem_id,NULL)) firstPass,
              COUNT(DISTINCT IF(e.created_at>=:since,DATE(e.created_at+INTERVAL 8 HOUR),NULL)) activeDays,
              COUNT(DISTINCT IF(e.reviewed_at>=:since,e.problem_id,NULL)) contributions
            FROM eligible e JOIN app_user u ON u.id=e.user_id
            WHERE u.role='STUDENT' AND u.status='ACTIVE' AND e.status='AC'
              AND (e.created_at>=:since OR e.reviewed_at>=:since)
            GROUP BY u.id ORDER BY solved DESC,u.id
            """).param("gid",group).param("cid",course).param("me",user)
                .param("since",days==0 ? java.time.LocalDateTime.of(1970,1,1,0,0)
                        : java.time.LocalDate.now(java.time.ZoneOffset.ofHours(8)).minusDays(days-1).atStartOfDay().minusHours(8))
                .query().listOfRows();
    }
}
