package com.oj.service;

import com.oj.security.LegacyCompatiblePasswordEncoder;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

class LegacyCompatiblePasswordEncoderTest {
    private final LegacyCompatiblePasswordEncoder encoder = new LegacyCompatiblePasswordEncoder();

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
