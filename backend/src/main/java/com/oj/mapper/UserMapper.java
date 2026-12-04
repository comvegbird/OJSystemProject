package com.oj.mapper;

import com.oj.entity.User;
import org.apache.ibatis.annotations.*;

@Mapper
public interface UserMapper {
    @Select("SELECT * FROM app_user WHERE username = #{username}")
    User findByUsername(@Param("username") String username);

    @Select("SELECT * FROM app_user WHERE id = #{id}")
    User findById(@Param("id") Long id);

    @Insert("INSERT INTO app_user(username, password_hash, display_name, role, status, created_at) " +
            "VALUES(#{username}, #{passwordHash}, #{displayName}, #{role}, #{status}, #{createdAt})")
    @Options(useGeneratedKeys = true, keyProperty = "id")
    int insert(User user);
}
