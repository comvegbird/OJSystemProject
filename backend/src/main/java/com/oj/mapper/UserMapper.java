package com.oj.mapper;

import com.oj.dto.AdminDtos.AdminUser;
import com.oj.entity.User;
import org.apache.ibatis.annotations.*;

import java.util.List;

@Mapper
public interface UserMapper {
    @Select("SELECT * FROM app_user WHERE username = #{username}")
    User findByUsername(@Param("username") String username);

    @Select("SELECT * FROM app_user WHERE id = #{id}")
    User findById(@Param("id") Long id);

    @Select("SELECT * FROM app_user WHERE id = #{id} FOR UPDATE")
    User lockUser(Long id);

    @Select("SELECT * FROM app_user WHERE username = #{username} FOR UPDATE")
    User lockUserByUsername(String username);

    @Insert("INSERT INTO app_user(username, password_hash, display_name, role, status, created_at) " +
            "VALUES(#{username}, #{passwordHash}, #{displayName}, #{role}, #{status}, #{createdAt})")
    @Options(useGeneratedKeys = true, keyProperty = "id")
    int insert(User user);

    String FILTER = """
            FROM app_user u WHERE 1 = 1
            <if test="role != null">AND u.role = #{role}</if>
            <if test="status != null">AND u.status = #{status}</if>
            <if test="keyword != null and keyword != ''">
                AND (LOCATE(#{keyword}, u.username) > 0 OR LOCATE(#{keyword}, u.display_name) > 0)
            </if>
            """;

    @Select("""
            <script>
            SELECT u.id, u.username, u.display_name, u.role, u.status, u.created_at,
                   (SELECT COUNT(*) FROM submission s WHERE s.user_id=u.id) AS submission_count,
                   EXISTS(SELECT 1 FROM admin_authority a WHERE a.user_id=u.id) AS is_super
            """ + FILTER + " ORDER BY u.id LIMIT #{limit} OFFSET #{offset}</script>")
    List<AdminUser> listForAdmin(String role, String status, String keyword, long offset, int limit);

    @Select("<script>SELECT COUNT(*) " + FILTER + "</script>")
    long countForAdmin(String role, String status, String keyword);

    @Select("SELECT COUNT(*) FROM submission WHERE user_id=#{id}")
    long countSubmissions(Long id);

    @Select("SELECT EXISTS(SELECT 1 FROM class_student WHERE student_id=#{id})")
    boolean hasMembership(Long id);

    @Select("""
            SELECT EXISTS(SELECT 1 FROM course WHERE teacher_id=#{id})
                OR EXISTS(SELECT 1 FROM class_group WHERE teacher_id=#{id})
            """)
    boolean ownsTeachingResources(Long id);

    @Select("SELECT EXISTS(SELECT 1 FROM admin_authority WHERE singleton_id=1 AND user_id=#{id})")
    boolean isSuper(Long id);

    @Select("SELECT user_id FROM admin_authority WHERE singleton_id=1 FOR UPDATE")
    Long lockAuthority();

    @Update("UPDATE admin_authority SET user_id=#{id} WHERE singleton_id=1")
    int transferAuthority(Long id);

    @Update("UPDATE app_user SET role=#{role}, status=#{status}, display_name=#{displayName} WHERE id=#{id}")
    int updateAccess(User user);

    @Update("UPDATE app_user SET password_hash=#{passwordHash} WHERE id=#{id}")
    int updatePassword(@Param("id") Long id, @Param("passwordHash") String passwordHash);

    @Delete("DELETE FROM app_user WHERE id=#{id}")
    int delete(Long id);
}
