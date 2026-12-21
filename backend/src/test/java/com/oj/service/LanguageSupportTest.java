package com.oj.service;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;

class LanguageSupportTest {
    @Test
    void normalizesSupportedLanguagesAndAliases() {
        assertEquals("python", LanguageSupport.normalizeOrDefault(null));
        assertEquals("python", LanguageSupport.normalizeOrDefault(" Python3 "));
        assertEquals("c", LanguageSupport.normalizeOrDefault("C"));
        assertEquals("cpp", LanguageSupport.normalizeOrDefault("C++"));
        assertEquals("cpp", LanguageSupport.normalizeOrDefault("cxx"));
        assertEquals("java", LanguageSupport.normalizeOrDefault("JAVA"));
    }

    @Test
    void rejectsUnknownLanguage() {
        assertNull(LanguageSupport.normalizeOrNull("ruby"));
        var error = assertThrows(AuthService.ApiException.class,
                () -> LanguageSupport.normalizeOrDefault("ruby"));
        assertEquals(400, error.getStatus());
        assertEquals(LanguageSupport.INVALID_MESSAGE, error.getMessage());
    }
}
