package com.oj.mapper;

import com.oj.entity.Problem;
import org.apache.ibatis.annotations.*;

import java.util.List;

@Mapper
public interface ProblemMapper {
    String SEARCH_FILTER = """
            FROM problem p WHERE 1=1
            <if test='role == "STUDENT"'>AND p.visibility = 'public'</if>
            <if test='role == "TEACHER"'>AND (p.visibility = 'public' OR p.created_by = #{userId})</if>
            <if test="keyword != null and keyword != ''">
                AND (p.title LIKE CONCAT('%', #{keyword}, '%') OR p.statement LIKE CONCAT('%', #{keyword}, '%'))
            </if>
            <if test="visibility != null and visibility != ''">AND p.visibility = #{visibility}</if>
            <if test='difficulty != null'>AND p.difficulty = #{difficulty}</if>
            <if test="tag != null and tag != ''">AND JSON_CONTAINS(p.tags, JSON_QUOTE(#{tag}))</if>
            <if test='chapterId != null'>
                AND EXISTS (
                    SELECT 1 FROM problem_knowledge_point pk JOIN knowledge_point kp ON kp.id = pk.knowledge_point_id
                    WHERE pk.problem_id = p.id AND kp.chapter_id = #{chapterId}
                    <if test='knowledgePointId != null'>AND kp.id = #{knowledgePointId}</if>
                )
            </if>
            """;
    @Insert("INSERT INTO problem(title, statement, difficulty, tags, visibility, time_limit_ms, memory_limit_kb, created_by, created_at) " +
            "VALUES(#{title}, #{statement}, #{difficulty}, #{tags}, #{visibility}, #{timeLimitMs}, #{memoryLimitKb}, #{createdBy}, #{createdAt})")
    @Options(useGeneratedKeys = true, keyProperty = "id")
    int insert(Problem problem);

    @Select("SELECT * FROM problem WHERE id = #{id}")
    Problem findById(@Param("id") Long id);

    @Select("SELECT * FROM problem WHERE id = #{id} FOR SHARE")
    Problem readForSubmission(Long id);

    @Select("SELECT * FROM problem WHERE id = #{id} FOR UPDATE")
    Problem lockProblem(Long id);

    @Select("<script>SELECT p.* " + SEARCH_FILTER + " ORDER BY p.created_at DESC, p.id DESC LIMIT #{limit} OFFSET #{offset}</script>")
    List<Problem> search(@Param("role") String role,
                         @Param("userId") Long userId,
                         @Param("keyword") String keyword,
                         @Param("difficulty") Integer difficulty,
                         @Param("tag") String tag,
                         @Param("visibility") String visibility,
                         @Param("chapterId") Long chapterId,
                         @Param("knowledgePointId") Long knowledgePointId,
                         @Param("offset") long offset,
                         @Param("limit") int limit);

    @Select("<script>SELECT COUNT(*) " + SEARCH_FILTER + "</script>")
    long count(@Param("role") String role,
               @Param("userId") Long userId,
               @Param("keyword") String keyword,
               @Param("difficulty") Integer difficulty,
               @Param("tag") String tag,
               @Param("visibility") String visibility,
               @Param("chapterId") Long chapterId,
               @Param("knowledgePointId") Long knowledgePointId);

    @Update("UPDATE problem SET title=#{title}, statement=#{statement}, difficulty=#{difficulty}, tags=#{tags}, " +
            "visibility=#{visibility}, time_limit_ms=#{timeLimitMs}, memory_limit_kb=#{memoryLimitKb} WHERE id=#{id}")
    int update(Problem problem);
}
