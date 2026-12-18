package com.oj.judge.docker;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;

class DockerExecutorTest {
    @Test
    void normalizesSupportedLanguageAliases() {
        assertEquals("python", DockerExecutor.normalizeLanguage(" Python3 "));
        assertEquals("c", DockerExecutor.normalizeLanguage("C"));
        assertEquals("cpp", DockerExecutor.normalizeLanguage("C++"));
        assertEquals("cpp", DockerExecutor.normalizeLanguage("cxx"));
        assertEquals("java", DockerExecutor.normalizeLanguage("JAVA"));
        assertNull(DockerExecutor.normalizeLanguage("ruby"));
        assertNull(DockerExecutor.normalizeLanguage(null));
    }
}
