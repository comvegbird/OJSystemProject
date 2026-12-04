package com.oj.mapper;

import com.oj.entity.Problem;
import org.apache.ibatis.annotations.*;

import java.util.List;

@Mapper
public interface ProblemMapper {
    @Insert("INSERT INTO problem(title, statement, difficulty, tags, visibility, time_limit_ms, memory_limit_kb, created_by, created_at) " +
            "VALUES(#{title}, #{statement}, #{difficulty}, #{tags}, #{visibility}, #{timeLimitMs}, #{memoryLimitKb}, #{createdBy}, #{createdAt})")
    @Options(useGeneratedKeys = true, keyProperty = "id")
    int insert(Problem problem);

    @Select("SELECT * FROM problem WHERE id = #{id}")
    Problem findById(@Param("id") Long id);

    @Select("<script>" +
            "SELECT * FROM problem WHERE 1=1 " +
            "<if test='role == \"STUDENT\"'>AND visibility = 'public'</if> " +
            "<if test='role == \"TEACHER\"'>AND (visibility = 'public' OR created_by = #{userId})</if> " +
            "<if test=\"keyword != null and keyword != ''\">AND (title LIKE CONCAT('%', #{keyword}, '%') OR statement LIKE CONCAT('%', #{keyword}, '%'))</if> " +
            "<if test='difficulty != null'>AND difficulty = #{difficulty}</if> " +
            "ORDER BY created_at DESC, id DESC" +
            "</script>")
    List<Problem> search(@Param("role") String role,
                         @Param("userId") Long userId,
                         @Param("keyword") String keyword,
                         @Param("difficulty") Integer difficulty,
                         @Param("offset") int offset,
                         @Param("limit") int limit);

    @Select("<script>" +
            "SELECT COUNT(*) FROM problem WHERE 1=1 " +
            "<if test='role == \"STUDENT\"'>AND visibility = 'public'</if> " +
            "<if test='role == \"TEACHER\"'>AND (visibility = 'public' OR created_by = #{userId})</if> " +
            "<if test=\"keyword != null and keyword != ''\">AND (title LIKE CONCAT('%', #{keyword}, '%') OR statement LIKE CONCAT('%', #{keyword}, '%'))</if> " +
            "<if test='difficulty != null'>AND difficulty = #{difficulty}</if> " +
            "</script>")
    long count(@Param("role") String role,
               @Param("userId") Long userId,
               @Param("keyword") String keyword,
               @Param("difficulty") Integer difficulty);

    @Update("UPDATE problem SET title=#{title}, statement=#{statement}, difficulty=#{difficulty}, tags=#{tags}, " +
            "visibility=#{visibility}, time_limit_ms=#{timeLimitMs}, memory_limit_kb=#{memoryLimitKb} WHERE id=#{id}")
    int update(Problem problem);
}
