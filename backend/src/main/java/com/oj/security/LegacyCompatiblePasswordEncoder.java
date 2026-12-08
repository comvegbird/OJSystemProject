package com.oj.security;

import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;

import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.PBEKeySpec;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.util.HexFormat;
import java.util.regex.Pattern;

public final class LegacyCompatiblePasswordEncoder implements PasswordEncoder {
    private static final Pattern W1_HASH = Pattern.compile(
            "pbkdf2_sha256\\$([1-9][0-9]{0,6})\\$([0-9a-f]{32})\\$([0-9a-f]{64})");
    // W1 defaulted to 120,000 iterations. Bound work for imported hashes.
    private static final int MAX_W1_ITERATIONS = 1_000_000;
    private final BCryptPasswordEncoder bcrypt = new BCryptPasswordEncoder();

    @Override
    public String encode(CharSequence rawPassword) {
        if (rawPassword == null || !fitsBcrypt(rawPassword)) {
            throw new IllegalArgumentException("BCrypt requires a password of at most 72 UTF-8 bytes");
        }
        return bcrypt.encode(rawPassword);
    }

    @Override
    public boolean matches(CharSequence rawPassword, String encodedPassword) {
        if (rawPassword == null || encodedPassword == null) return false;
        var legacy = W1_HASH.matcher(encodedPassword);
        if (!legacy.matches()) {
            return fitsBcrypt(rawPassword) && bcrypt.matches(rawPassword, encodedPassword);
        }
        int iterations = Integer.parseInt(legacy.group(1));
        if (iterations > MAX_W1_ITERATIONS) return false;
        var hex = HexFormat.of();
        var spec = new PBEKeySpec(rawPassword.toString().toCharArray(), hex.parseHex(legacy.group(2)), iterations, 256);
        try {
            byte[] actual = SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(spec).getEncoded();
            return MessageDigest.isEqual(actual, hex.parseHex(legacy.group(3)));
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException("Unable to verify the W1 password hash", e);
        } finally {
            spec.clearPassword();
        }
    }

    private boolean fitsBcrypt(CharSequence rawPassword) {
        return rawPassword.toString().getBytes(StandardCharsets.UTF_8).length <= 72;
    }
}
