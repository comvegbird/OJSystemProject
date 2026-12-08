package com.oj.mapper;

import com.oj.dto.SolutionDtos.ManagedSummary;
import com.oj.dto.SolutionDtos.Version;
import com.oj.entity.ReferenceSolution;
import com.oj.entity.ReferenceSolution.Revision;
import org.apache.ibatis.annotations.*;

import java.time.LocalDateTime;
import java.util.List;

@Mapper
public interface ReferenceSolutionMapper {
    String TAGS = """
            (SELECT JSON_ARRAYAGG(t.tag) FROM reference_solution_tag t
             WHERE t.solution_id = r.solution_id AND t.revision = r.revision) AS tags_json
            """;
    String SUMMARY_COLUMNS = """
            r.solution_id, r.revision, r.title, r.strategy, r.time_complexity, r.space_complexity,
            r.kind, s.available_from,
            """ + TAGS;
    String VISIBLE = """
            FROM reference_solution s
            JOIN reference_solution_revision r ON r.solution_id = s.id AND r.revision = s.published_revision_id
            WHERE s.problem_id = #{problemId} AND s.assignment_id &lt;=> #{assignmentId}
              AND s.state = 'PUBLISHED' AND s.available_from &lt;= #{now}
            """;
    String FILTER = """
            <if test="strategy != null">AND r.strategy = #{strategy}</if>
            <if test="tag != null">
                AND EXISTS (SELECT 1 FROM reference_solution_tag tag
                            WHERE tag.solution_id = r.solution_id AND tag.revision = r.revision AND tag.tag = #{tag})
            </if>
            """;
    String OWNED = """
            WHERE s.owner_teacher_id = #{teacherId} AND s.problem_id = #{problemId}
              AND s.assignment_id &lt;=> #{assignmentId}
            """;

    @Insert("""
            INSERT INTO reference_solution(problem_id, owner_teacher_id, assignment_id)
            VALUES(#{problemId}, #{ownerTeacherId}, #{assignmentId})
            """)
    @Options(useGeneratedKeys = true, keyProperty = "id")
    void insert(ReferenceSolution solution);

    @Select("SELECT * FROM reference_solution WHERE id = #{id}")
    ReferenceSolution find(Long id);

    @Select("SELECT * FROM reference_solution WHERE id = #{id} FOR UPDATE")
    ReferenceSolution lock(Long id);

    @Select("""
            <script>SELECT s.id, r.title, r.strategy, s.state, s.latest_revision,
                s.published_revision_id AS published_revision, s.available_from
            FROM reference_solution s
            JOIN reference_solution_revision r ON r.solution_id = s.id AND r.revision = s.latest_revision
            """ + OWNED + " ORDER BY s.id DESC LIMIT #{size} OFFSET #{offset}</script>")
    List<ManagedSummary> listOwned(Long teacherId, Long problemId, Long assignmentId, long offset, int size);

    @Select("<script>SELECT COUNT(*) FROM reference_solution s " + OWNED + "</script>")
    long countOwned(Long teacherId, Long problemId, Long assignmentId);

    @Insert("""
            INSERT INTO reference_solution_revision(
                solution_id, revision, kind, title, strategy, approach, time_complexity, space_complexity,
                language, reference_code, teacher_comment, source_submission_id, created_at)
            VALUES(#{solutionId}, #{revision}, #{kind}, #{title}, #{strategy}, #{approach}, #{timeComplexity},
                #{spaceComplexity}, #{language}, #{referenceCode}, #{teacherComment}, #{sourceSubmissionId}, #{createdAt})
            """)
    void insertRevision(Revision revision);

    @Insert("""
            <script>
            INSERT INTO reference_solution_tag(solution_id, revision, tag) VALUES
            <foreach item="tag" collection="tags" separator=",">(#{id}, #{revision}, #{tag})</foreach>
            </script>
            """)
    void insertTags(Long id, int revision, List<String> tags);

    @Select("SELECT r.*, " + TAGS + """
            FROM reference_solution_revision r WHERE r.solution_id = #{id} AND r.revision = #{revision}
            """)
    Revision findRevision(Long id, int revision);

    @Select("""
            SELECT revision, title, created_at FROM reference_solution_revision
            WHERE solution_id = #{id} ORDER BY revision DESC
            """)
    List<Version> listVersions(Long id);

    @Update("UPDATE reference_solution SET latest_revision = #{revision} WHERE id = #{id}")
    void advance(Long id, int revision);

    @Update("""
            UPDATE reference_solution SET state = 'PUBLISHED', published_revision_id = #{revision},
                available_from = #{availableFrom}, published_at = #{publishedAt}
            WHERE id = #{id}
            """)
    void publish(Long id, int revision, LocalDateTime availableFrom, LocalDateTime publishedAt);

    @Update("UPDATE reference_solution SET state = 'WITHDRAWN' WHERE id = #{id} AND state <> 'WITHDRAWN'")
    void withdraw(Long id);

    @Select("<script>SELECT " + SUMMARY_COLUMNS + VISIBLE + FILTER + """
            ORDER BY s.available_from DESC, s.id DESC LIMIT #{size} OFFSET #{offset}</script>
            """)
    List<Revision> listPublished(Long problemId, Long assignmentId, LocalDateTime now,
                                 String strategy, String tag, long offset, int size);

    @Select("<script>SELECT COUNT(*) " + VISIBLE + FILTER + "</script>")
    long countPublished(Long problemId, Long assignmentId, LocalDateTime now, String strategy, String tag);

    @Select("<script>SELECT r.*, s.available_from, " + TAGS + VISIBLE + " AND s.id = #{id}</script>")
    Revision findPublished(Long id, Long problemId, Long assignmentId, LocalDateTime now);
}
