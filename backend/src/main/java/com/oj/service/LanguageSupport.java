package com.oj.service;

import java.util.Locale;
import java.util.Map;

public final class LanguageSupport {
    public static final String DEFAULT = "python";
    public static final String INVALID_MESSAGE = "仅支持 Python、C、C++、Java 语言";

    private static final Map<String, String> ALIASES = Map.ofEntries(
            Map.entry("python", "python"),
            Map.entry("python3", "python"),
            Map.entry("py", "python"),
            Map.entry("c", "c"),
            Map.entry("gcc", "c"),
            Map.entry("cpp", "cpp"),
            Map.entry("c++", "cpp"),
            Map.entry("cxx", "cpp"),
            Map.entry("g++", "cpp"),
            Map.entry("java", "java")
    );

    private LanguageSupport() {
    }

    public static String normalizeOrNull(String value) {
        if (value == null) return null;
        String key = value.strip().toLowerCase(Locale.ROOT);
        if (key.isEmpty()) return null;
        return ALIASES.get(key);
    }

    public static String normalizeOrDefault(String value) {
        if (value == null || value.isBlank()) return DEFAULT;
        String normalized = normalizeOrNull(value);
        if (normalized == null) throw new AuthService.ApiException(400, INVALID_MESSAGE);
        return normalized;
    }
}
