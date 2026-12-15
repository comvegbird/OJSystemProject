package com.oj.service;

import com.oj.service.AuthService.ApiException;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import java.util.List;
import java.util.Map;

@Service
@Transactional
public class ClassShowcase {
    private final TeachingService teaching;
    private final JdbcClient db;

    public ClassShowcase(TeachingService teaching, JdbcClient db) {
        this.teaching=teaching;
        this.db=db;
    }

    private static final String ELIGIBLE = """
        FROM submission s JOIN assignment a ON a.id=s.assignment_id
        JOIN assignment_problem ap ON ap.assignment_id=a.id AND ap.problem_id=s.problem_id
        JOIN class_student cs ON cs.student_id=s.user_id AND cs.class_id=a.class_id
        JOIN problem p ON p.id=s.problem_id JOIN app_user u ON u.id=s.user_id
        WHERE a.id=:aid AND s.is_practice=0 AND s.status='AC' AND p.visibility IN ('class','public')
        AND a.status<>'DRAFT' AND a.deadline IS NOT NULL AND s.created_at<a.deadline
        AND u.status='ACTIVE' AND u.role='STUDENT'
        """;

    public void contribute(long aid,long sid,long student,String explanation) {
        teaching.requireAssignmentAccess(aid,student,"STUDENT");
        if (explanation==null || explanation.isBlank() || explanation.length()>1500)
            throw new ApiException(400,"请填写 1 到 1500 字的解题思路");
        // One immutable submission per consent. A withdrawn post cannot be republished by the teacher.
        int n=db.sql("INSERT IGNORE INTO class_showcase(submission_id,explanation,state) SELECT s.id,:note,'PENDING' "
                + ELIGIBLE + " AND s.user_id=:student AND s.id=:sid")
            .param("aid",aid).param("student",student).param("sid",sid).param("note",explanation.strip()).update();
        if(n==0) throw new ApiException(409,"仅限有截止时间的正式通过提交，每份提交只能投稿一次");
    }

    public void withdraw(long aid,long sid,long student) {
        int n=db.sql("""
            UPDATE class_showcase x JOIN submission s ON x.submission_id=s.id
            SET x.state='WITHDRAWN',x.explanation=''
            WHERE s.user_id=:uid AND s.id=:sid AND s.assignment_id=:aid AND x.state IN ('PENDING','APPROVED')
            """).param("uid",student).param("sid",sid).param("aid",aid).update();
        if(n==0) throw new ApiException(404,"未找到可撤回的投稿");
    }

    public void review(long aid,long sid,long teacher,boolean approve) {
        teaching.requireAssignmentManagement(aid,teacher,"TEACHER");
        int n=db.sql("""
            UPDATE class_showcase x JOIN submission s ON s.id=x.submission_id
            JOIN assignment a ON a.id=s.assignment_id JOIN class_student cs ON cs.class_id=a.class_id AND cs.student_id=s.user_id
            SET x.state=:state,x.reviewed_at=UTC_TIMESTAMP(3)
            WHERE a.id=:aid AND s.id=:sid AND (x.state='PENDING' OR (x.state='APPROVED' AND :state='DECLINED'))
            """).param("state",approve?"APPROVED":"DECLINED").param("sid",sid).param("aid",aid).update();
        if(n==0) throw new ApiException(409,"投稿已撤回或已处理，请刷新");
    }

    @Transactional(readOnly=true)
    public List<Map<String,Object>> list(long aid,long user,String role) {
        teaching.requireAssignmentAccess(aid,user,role);
        boolean teacher="TEACHER".equals(role);
        String from=ELIGIBLE.replace("FROM submission s","FROM submission s JOIN class_showcase x ON x.submission_id=s.id");
        return db.sql("""
            SELECT IF(:staff OR s.user_id=:uid,s.id,NULL) submissionId,s.problem_id problemId,
                p.title,x.explanation,x.state,s.user_id=:uid mine,
                IF(:staff,u.display_name,NULL) author, IF(:staff,NULL,s.code) code,s.language
            """ + from + """
            AND x.state<>'WITHDRAWN' AND (:staff OR s.user_id=:uid OR (x.state='APPROVED' AND a.deadline<=UTC_TIMESTAMP(3)))
            ORDER BY x.created_at DESC
            """).param("aid",aid).param("uid",user).param("staff",teacher).query().listOfRows();
    }
}
