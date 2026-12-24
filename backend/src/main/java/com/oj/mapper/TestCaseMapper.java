package com.oj.mapper;

import com.oj.entity.TestCase;
import org.apache.ibatis.annotations.*;

import java.util.List;

@Mapper
public interface TestCaseMapper {
    @Insert("INSERT INTO test_case(problem_id, case_no, input_data, expected_output, is_hidden, explanation) " +
            "VALUES(#{problemId}, #{caseNo}, #{inputData}, #{expectedOutput}, #{isHidden}, #{explanation})")
    int insert(TestCase testCase);

    @Select("SELECT * FROM test_case WHERE problem_id = #{problemId} ORDER BY case_no")
    List<TestCase> findByProblemId(@Param("problemId") Long problemId);

    @Select("SELECT * FROM test_case WHERE problem_id = #{problemId} AND is_hidden = 0 ORDER BY case_no")
    List<TestCase> findPublicByProblemId(@Param("problemId") Long problemId);

    @Select("SELECT case_no, input_data, expected_output FROM test_case WHERE problem_id = #{problemId} AND is_hidden = 0 ORDER BY case_no LIMIT 3")
    List<TestCase> findPublicForAnalysis(long problemId);

    @Select("SELECT COUNT(*) FROM test_case WHERE problem_id = #{problemId} AND is_hidden = 1")
    int countHidden(@Param("problemId") Long problemId);

    @Delete("DELETE FROM test_case WHERE problem_id = #{problemId}")
    int deleteByProblemId(@Param("problemId") Long problemId);
}
