package com.oj.service;

import com.oj.security.LegacyCompatiblePasswordEncoder;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/**
 * 历史密码编码器兼容测试：校验 W1 的 PBKDF2 哈希验证与新版 BCrypt 密码写入。
 */
class LegacyCompatiblePasswordEncoderTest {
    private final LegacyCompatiblePasswordEncoder encoder = new LegacyCompatiblePasswordEncoder();

    /** 可验证 W1 PBKDF2-SHA256 哈希且不截断超过 72 字节的 UTF-8 密码，并拒绝篡改后的哈希。 */
    @Test
    void verifiesPythonW1Utf8FixtureWithoutTruncatingLongPasswords() {
        String raw = "p".repeat(73) + "密🔐";
        String stored = "pbkdf2_sha256$120000$000102030405060708090a0b0c0d0e0f$"
                + "c0f7a397b443a191b0922725c8eae4864a10512439e17f11d14b4ea02262d19a";
        assertTrue(encoder.matches(raw, stored));
        assertFalse(encoder.matches(raw.substring(0, 72), stored));
        assertFalse(encoder.matches(raw, stored.replace("120000", "1000001")));
        assertFalse(encoder.matches(raw, stored.substring(0, stored.length() - 1)));
        assertFalse(encoder.matches(raw, raw));
    }

    /** 新密码使用随机盐 BCrypt（$2a$10$）写入，相同密码两次结果不同，并拒绝超过 72 字节的密码。 */
    @Test
    void writesSaltedBcryptAndRejectsByteOverflowForNewPasswords() {
        String raw = "密".repeat(24);
        String first = encoder.encode(raw);
        String second = encoder.encode(raw);
        assertTrue(first.startsWith("$2a$10$"));
        assertNotEquals(first, second);
        assertTrue(encoder.matches(raw, first));
        assertFalse(encoder.matches(raw + "x", first));
        assertThrows(IllegalArgumentException.class, () -> encoder.encode(raw + "x"));
    }
}
