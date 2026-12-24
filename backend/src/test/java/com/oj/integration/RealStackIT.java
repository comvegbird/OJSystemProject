package com.oj.integration;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.oj.config.RabbitConfig;
import com.oj.dto.ApiDtos.SubmissionCreateRequest;
import com.oj.mongodb.DiagnosticsService;
import com.oj.outbox.JudgeOutbox;
import com.oj.redis.RedisService;
import com.oj.service.SubmissionService;
import org.bson.Document;
import org.flywaydb.core.Flyway;
import org.junit.jupiter.api.Test;
import org.springframework.amqp.rabbit.connection.CorrelationData;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.data.mongodb.core.MongoTemplate;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.ResultActions;
import org.springframework.transaction.support.TransactionTemplate;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Duration;
import java.time.LocalDateTime;
import java.time.ZoneOffset;
import java.util.ArrayList;
import java.util.Base64;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.function.Predicate;
import java.util.function.Supplier;

import static org.assertj.core.api.Assertions.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

/**
 * 真实环境集成测试：连接隔离的 MySQL、Redis、MongoDB、RabbitMQ 与判题 Worker，
 * 覆盖 W1 回归、教学全链路、管理员权限、数据库迁移、限流及消息可靠性等场景。
 */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.DEFINED_PORT)
@AutoConfigureMockMvc
@ActiveProfiles("test")
class RealStackIT {
    private static final String CORRECT = "print(sum(map(int, input().split())))";
    private static final String WRONG = "print(0)";
    @Autowired MockMvc mvc;
    @Autowired ObjectMapper json;
    @Autowired JdbcTemplate db;
    @Autowired TransactionTemplate transactions;
    @Autowired PasswordEncoder encoder;
    @Autowired SubmissionService submissions;
    @Autowired RedisService statusCache;
    @Autowired StringRedisTemplate redis;
    @Autowired RabbitTemplate rabbit;
    @Autowired MongoTemplate mongo;
    @Autowired DiagnosticsService diagnostics;

    /** 启动前校验测试仅连接隔离的临时数据库路径，避免误用其他环境数据。 */
    @DynamicPropertySource
    static void guardDisposableDatabases(DynamicPropertyRegistry registry) {
        expectDatabase("OJ_IT_DATABASE", "/oj_w2_test");
        expectDatabase("OJ_IT_MIGRATION_DATABASE", "/oj_w2_migration_test");
        expectDatabase("OJ_IT_MONGO", "/oj_w2_test");
    }

    /** 校验指定环境变量的数据库 URL 指向预期的隔离库路径，否则拒绝启动测试。 */
    private static void expectDatabase(String key, String expectedPath) {
        String url = System.getenv(key);
        if (url == null || !expectedPath.equals(URI.create(url.replaceFirst("^jdbc:", "")).getPath())) {
            throw new IllegalStateException("Run with the isolated Stage 6 Compose databases: invalid " + key);
        }
    }

    /** W1 回归：校验旧版 PBKDF2 登录、角色权限、题目可见性、练习判题、提交历史与禁用账号失效。 */
    @Test
    void weekOneAuthenticationProblemVisibilityAndSubmissionHistory() throws Exception {
        Account student = newAccount("STUDENT");
        Account other = newAccount("STUDENT");
        // W1 FastAPI PBKDF2-HMAC-SHA256 using its default 120,000 iterations.
        String w1Hash = "pbkdf2_sha256$120000$0123456789abcdeffedcba9876543210"
                + "$53020ce8a0d34eed28d31be2db374e21c0358a02e99c7318a675656fc8f6bc9a";
        db.update("UPDATE app_user SET password_hash=? WHERE id=?", w1Hash, student.id());
        String teacher = login("teacher1");
        String admin = login("admin");
        String studentToken = login(student.username());
        assertThat(getData("/api/me", studentToken).path("username").asText()).isEqualTo(student.username());
        assertThat(getData("/api/auth/me", studentToken).path("role").asText()).isEqualTo("STUDENT");
        response(mvc.perform(post("/api/auth/login").contentType("application/json")
                .content(json.writeValueAsString(Map.of("username", student.username(), "password", "wrong")))), 401);
        mvc.perform(get("/api/me")).andExpect(status().isUnauthorized());
        response(mvc.perform(get("/api/problems/999999999999999999999")
                .header("Authorization", bearer(studentToken))), 400);
        response(mvc.perform(get("/api/missing-stage6")
                .header("Authorization", bearer(studentToken))), 404);

        String title = "W1-JUnit-" + suffix();
        response(postJson("/api/problems", studentToken, problem(title, "public")), 403);
        long publicId = data(postJson("/api/problems", teacher, problem(title, "public"))).path("id").asLong();
        long classId = data(postJson("/api/problems", teacher, problem(title + "-class", "class"))).path("id").asLong();
        JsonNode list = getData("/api/problems?keyword=" + title + "&tag=JUnit&pageSize=1", studentToken);
        assertThat(list.path("total").asInt()).isEqualTo(1);
        assertThat(list.path("items").get(0).path("id").asLong()).isEqualTo(publicId);
        JsonNode visible = getData("/api/problems/" + publicId, studentToken);
        assertThat(visible.path("samples").size()).isEqualTo(1);
        assertThat(visible.has("hiddenTestCaseCount")).isFalse();
        assertThat(getData("/api/problems/" + publicId, teacher).path("hiddenTestCaseCount").asInt()).isEqualTo(1);
        response(getJson("/api/problems/" + classId, studentToken), 404);
        response(postJson("/api/submissions", teacher, Map.of("problemId", publicId, "code", CORRECT)), 403);
        response(postJson("/api/submissions", studentToken, Map.of("problemId", publicId, "code", "")), 400);

        long id = submit(studentToken, publicId, null, WRONG);
        JsonNode terminal = waitForVerdict(studentToken, id, "WA");
        assertThat(terminal.path("isPractice").asBoolean()).isTrue();
        assertThat(terminal.path("code").asText()).isEqualTo(WRONG);
        assertThat(getData("/api/me/submissions?problemId=" + publicId + "&status=WA&pageSize=1", studentToken)
                .path("items").get(0).path("id").asLong()).isEqualTo(id);
        assertThat(getData("/api/me/submissions?problemId=" + publicId + "&status=AC", studentToken)
                .path("total").asInt()).isZero();
        assertThat(getData("/api/submissions/" + id, admin).path("id").asLong()).isEqualTo(id);
        response(getJson("/api/submissions/" + id, teacher), 403);
        String otherToken = login(other.username());
        response(getJson("/api/submissions/" + id, otherToken), 403);
        response(getJson("/api/submissions/" + id + "/diagnostics", otherToken), 403);
        db.update("UPDATE app_user SET status='DISABLED' WHERE id=?", student.id());
        mvc.perform(get("/api/me").header("Authorization", bearer(studentToken))).andExpect(status().isUnauthorized());
        System.out.printf("PASS W1 regression practice submission=%d status=WA; legacy PBKDF2 login, roles, hidden cases and history%n", id);
    }

    /** 教学全链路冒烟：覆盖课程到作业的创建与权限校验、作业提交判题、统计、诊断脱敏及 AC 进度保留。 */
    @Test
    void completeTeachingSmokePreservesAcceptedProgress() throws Exception {
        String teacher = login("teacher1");
        String studentToken;
        Account learner = newAccount("STUDENT");
        Account outsider = newAccount("STUDENT");
        Account stranger = newAccount("TEACHER");
        studentToken = login(learner.username());
        String outsiderToken = login(outsider.username());
        String strangerToken = login(stranger.username());
        long course = getData("/api/courses", teacher).get(0).path("id").asLong();
        String tag = suffix();
        long chapter = data(postJson("/api/chapters", teacher,
                Map.of("courseId", course, "title", "动态规划回归-" + tag))).path("id").asLong();
        long point = data(postJson("/api/knowledge-points", teacher,
                Map.of("chapterId", chapter, "title", "最优子结构-" + tag))).path("id").asLong();
        long problem = data(postJson("/api/problems", teacher, problem("教学验证-" + tag, "public"))).path("id").asLong();
        response(mvc.perform(put("/api/problems/" + problem + "/knowledge-points")
                .header("Authorization", bearer(teacher)).contentType("application/json")
                .content(json.writeValueAsString(Map.of("knowledgePointIds", List.of(point))))), 200);
        long group = data(postJson("/api/classes", teacher,
                Map.of("courseId", course, "name", "教学回归班-" + tag))).path("id").asLong();
        String members = "/api/classes/" + group + "/students";
        response(postJson(members, teacher, Map.of("studentId", learner.id())), 200);
        response(postJson(members, teacher, Map.of("studentId", learner.id())), 409);
        response(getJson(members, strangerToken), 403);
        response(getJson(members, studentToken), 403);
        assertThat(getData(members, teacher).get(0).path("id").asLong()).isEqualTo(learner.id());
        response(mvc.perform(delete(members + "/" + learner.id()).header("Authorization", bearer(teacher))), 200);
        assertThat(getData(members, teacher).size()).isZero();
        response(getJson("/api/courses/" + course + "/chapters", studentToken), 403);
        response(postJson(members, teacher, Map.of("studentId", learner.id())), 200);
        assertThat(getData("/api/chapters/" + chapter + "/problems?knowledgePointId=" + point, studentToken)
                .path("items").get(0).path("id").asLong()).isEqualTo(problem);

        Map<String, Object> request = Map.of("classId", group, "chapterId", chapter, "title", "教学作业-" + tag,
                "problemIds", List.of(problem));
        response(postJson("/api/assignments", teacher, Map.of("classId", group, "title", "empty", "problemIds", List.of())), 400);
        response(postJson("/api/assignments", teacher, Map.of("classId", group, "title", "invalid",
                "chapterId", Long.MAX_VALUE, "problemIds", List.of(problem))), 400);
        response(postJson("/api/assignments", teacher, Map.of("classId", group, "title", "duplicate", "problemIds",
                List.of(problem, problem))), 400);
        long assignment = data(postJson("/api/assignments", teacher, request)).path("id").asLong();
        String assignmentUrl = "/api/assignments/" + assignment;
        response(getJson(assignmentUrl, studentToken), 404);
        response(postJson("/api/submissions", studentToken,
                Map.of("problemId", problem, "assignmentId", assignment, "code", CORRECT)), 404);
        assertThat(data(postJson(assignmentUrl + "/publish", teacher, Map.of())).path("status").asText()).isEqualTo("PUBLISHED");
        response(mvc.perform(put(assignmentUrl).header("Authorization", bearer(teacher))
                .contentType("application/json").content(json.writeValueAsString(request))), 409);
        response(getJson(assignmentUrl, outsiderToken), 403);
        response(getJson(assignmentUrl + "/statistics", studentToken), 403);
        response(getJson(assignmentUrl + "/statistics", strangerToken), 403);
        response(getJson(assignmentUrl + "/submissions", studentToken), 403);
        response(getJson(assignmentUrl + "/submissions", strangerToken), 403);
        response(postJson("/api/submissions", outsiderToken,
                Map.of("problemId", problem, "assignmentId", assignment, "code", CORRECT)), 403);

        long expired = data(postJson("/api/assignments", teacher, Map.of("classId", group, "title", "已截止-" + tag,
                "problemIds", List.of(problem), "deadline", LocalDateTime.now(ZoneOffset.UTC).minusMinutes(1).toString())))
                .path("id").asLong();
        data(postJson("/api/assignments/" + expired + "/publish", teacher, Map.of()));
        response(postJson("/api/submissions", studentToken,
                Map.of("problemId", problem, "assignmentId", expired, "code", CORRECT)), 409);
        long practice = data(postJson("/api/submissions", studentToken,
                Map.of("problemId", problem, "assignmentId", expired, "code", CORRECT, "practice", true))).path("id").asLong();
        assertThat(waitForVerdict(studentToken, practice, "AC").path("isPractice").asBoolean()).isTrue();
        response(getJson("/api/submissions/" + practice, teacher), 403);
        assertThat(getData("/api/assignments/" + expired + "/statistics", teacher).path("submissionCount").asInt()).isZero();

        long wrong = submit(studentToken, problem, assignment, WRONG);
        waitForVerdict(studentToken, wrong, "WA");
        long correct = submit(studentToken, problem, assignment, CORRECT);
        waitForVerdict(studentToken, correct, "AC");
        long retry = submit(studentToken, problem, assignment, WRONG);
        waitForVerdict(studentToken, retry, "WA");
        assertThat(getData(assignmentUrl, studentToken).path("problemProgress").path(Long.toString(problem)).asText()).isEqualTo("AC");
        assertThat(getData("/api/submissions/" + correct, teacher).path("assignmentId").asLong()).isEqualTo(assignment);
        response(getJson("/api/submissions/" + correct, strangerToken), 403);
        response(getJson("/api/submissions/" + correct + "/diagnostics", outsiderToken), 403);
        JsonNode stats = getData(assignmentUrl + "/statistics", teacher);
        assertThat(stats.path("acceptedStudents").asLong()).isEqualTo(1);
        assertThat(stats.path("studentCount").asLong()).isEqualTo(1);
        assertThat(stats.path("submissionCount").asLong()).isEqualTo(3);
        JsonNode filtered = getData(assignmentUrl + "/submissions?status=WA&pageSize=1&studentId=" + learner.id(), teacher);
        assertThat(filtered.path("total").asInt()).isEqualTo(2);
        assertThat(filtered.path("items").get(0).path("id").asLong()).isEqualTo(retry);
        assertThat(filtered.path("items").get(0).has("code")).isFalse();
        assertThat(filtered.path("items").get(0).has("errorMessage")).isFalse();
        assertThat(getData(assignmentUrl + "/students", teacher).get(0).path("acceptedProblems").asInt()).isEqualTo(1);
        assertThat(getData("/api/submissions/" + wrong + "/diagnostics", studentToken).path("judgeResult").asText()).isEqualTo("WA");
        assertThat(getData("/api/submissions/" + correct + "/diagnostics", studentToken).path("judgeResult").asText()).isEqualTo("AC");
        String diagnosticPath = "/api/submissions/" + correct + "/diagnostics";
        var collection = mongo.getCollection("judge_diagnostics");
        collection.updateOne(new Document("submissionId", correct), new Document("$set",
                new Document("testCases.1.expectedOutput", "historical hidden value")
                        .append("diagnostics.internalTrace", "historical service detail")));
        JsonNode teacherReport = getData(diagnosticPath, teacher);
        assertThat(teacherReport.has("jobId")).isFalse();
        assertThat(teacherReport.path("testCases").get(1).path("hidden").asBoolean()).isTrue();
        assertThat(teacherReport.path("testCases").get(1).has("expectedOutput")).isFalse();
        assertThat(teacherReport.path("diagnostics").has("internalTrace")).isFalse();
        JsonNode studentReport = getData(diagnosticPath, studentToken);
        assertThat(studentReport.has("jobId")).isFalse();
        assertThat(studentReport.path("testCases").size()).isEqualTo(1);
        assertThat(getData(diagnosticPath, login("admin")).path("diagnostics").has("internalTrace")).isTrue();
        long extraPoint = data(postJson("/api/knowledge-points", teacher,
                Map.of("chapterId", chapter, "title", "待删除知识点-" + tag))).path("id").asLong();
        response(mvc.perform(put("/api/problems/" + problem + "/knowledge-points")
                .header("Authorization", bearer(teacher)).contentType("application/json")
                .content(json.writeValueAsString(Map.of("knowledgePointIds", List.of(point, extraPoint))))), 200);
        response(mvc.perform(delete("/api/knowledge-points/" + extraPoint)
                .header("Authorization", bearer(studentToken))), 403);
        response(mvc.perform(delete("/api/knowledge-points/" + extraPoint)
                .header("Authorization", bearer(strangerToken))), 403);
        response(mvc.perform(delete("/api/knowledge-points/" + extraPoint)
                .header("Authorization", bearer(teacher))), 200);
        response(mvc.perform(delete("/api/knowledge-points/" + extraPoint)
                .header("Authorization", bearer(teacher))), 404);
        assertThat(getData("/api/chapters/" + chapter + "/knowledge-points", teacher).findValues("id"))
                .extracting(JsonNode::asLong).containsExactly(point);
        JsonNode remainingPoints = getData("/api/problems/" + problem + "/knowledge-points", teacher);
        assertThat(remainingPoints.size()).isEqualTo(1);
        assertThat(remainingPoints.get(0).asLong()).isEqualTo(point);
        System.out.println("PASS diagnostics keep historical internal fields scoped to admins");
        Files.writeString(Path.of("target/stage6-smoke.json"), json.writeValueAsString(
                Map.of("student", learner.username(), "assignment", assignment, "WA", wrong, "AC", correct)));
        System.out.printf("PASS teaching chain chapter=%d point=%d class=%d assignment=%d student=%d WA=%d AC=%d WA=%d progress=AC stats=%s%n",
                chapter, point, group, assignment, learner.id(), wrong, correct, retry, stats);
    }

    /** 管理员账号与权限：覆盖管理员专属接口、角色状态即时生效、超级管理员转让保护及账号删除。 */
    @Test
    void adminAccountPermissionsAndDiagnosticScope() throws Exception {
        String admin = login("admin");
        String teacher = login("teacher1");
        String username = "account-" + suffix();
        String path = "/api/admin/users";
        response(getJson(path, teacher), 403);
        response(getJson("/api/admin/submissions", teacher), 403);
        var created = postJson(path, admin, Map.of("username", username, "displayName", "W2 回归",
                "password", "123456", "role", "student")).andExpect(status().isCreated()).andExpect(jsonPath("$.code").value(0));
        long id = json.readTree(created.andReturn().getResponse().getContentAsByteArray()).path("data").path("id").asLong();
        String token = login(username);
        String account = path + "/" + id;
        response(mvc.perform(patch(account).header("Authorization", bearer(admin)).contentType("application/json")
                .content("{\"status\":\"DISABLED\"}")), 200);
        getJson("/api/me", token).andExpect(status().isUnauthorized());
        response(mvc.perform(patch(account).header("Authorization", bearer(admin)).contentType("application/json")
                .content("{\"status\":\"ACTIVE\",\"role\":\"TEACHER\"}")), 200);
        assertThat(getData("/api/me", token).path("role").asText()).isEqualTo("TEACHER");
        JsonNode listed = getData(path + "?keyword=" + username + "&role=teacher&pageSize=1", admin);
        assertThat(listed.path("total").asInt()).isEqualTo(1);
        assertThat(listed.path("items").get(0).has("passwordHash")).isFalse();
        long rootId = getData("/api/me", admin).path("id").asLong();
        response(mvc.perform(patch(path + "/" + rootId).header("Authorization", bearer(admin))
                .contentType("application/json").content("{\"status\":\"DISABLED\"}")), 400);
        response(postJson("/api/admin/transfer-super", admin, Map.of("userId", id)), 400);
        response(mvc.perform(patch(account).header("Authorization", bearer(admin)).contentType("application/json")
                .content("{\"role\":\"ADMIN\"}")), 200);
        response(postJson("/api/admin/transfer-super", token, Map.of("userId", rootId)), 403);
        assertThat(data(postJson("/api/admin/transfer-super", admin, Map.of("userId", id))).path("isSuper").asBoolean()).isTrue();
        try {
            response(mvc.perform(patch(account).header("Authorization", bearer(admin)).contentType("application/json")
                    .content("{\"status\":\"DISABLED\"}")), 403);
            response(mvc.perform(delete(account).header("Authorization", bearer(admin))), 403);
        } finally {
            assertThat(data(postJson("/api/admin/transfer-super", token, Map.of("userId", rootId)))
                    .path("isSuper").asBoolean()).isTrue();
        }
        response(mvc.perform(delete(account).header("Authorization", bearer(admin))), 200);
        getJson("/api/me", token).andExpect(status().isUnauthorized());
        System.out.println("PASS administrator authentication, immediate role and status changes, authority transfer and protection");
    }

    /** MySQL 迁移与事务：校验 Flyway V1→V7 升级保留历史数据，以及事务回滚后提交/任务/Outbox 均不残留。 */
    @Test
    void mysqlMigrationUpgradeAndTransactionalRollback() throws Exception {
        String migrationUrl = System.getenv("OJ_IT_MIGRATION_DATABASE");
        String username = System.getenv("OJ_IT_DB_USER");
        String password = System.getenv("OJ_IT_DB_PASSWORD");
        var migrationDb = new JdbcTemplate(new DriverManagerDataSource(migrationUrl, username, password));
        Flyway before = Flyway.configure().dataSource(migrationUrl, username, password)
                .locations("classpath:db/migration").cleanDisabled(false).target("1").load();
        before.clean();
        before.migrate();
        migrationDb.update("UPDATE problem SET title='retained before V2' WHERE id=1");
        Flyway versionFour = Flyway.configure().dataSource(migrationUrl, username, password)
                .locations("classpath:db/migration").target("4").load();
        assertThat(versionFour.migrate().migrationsExecuted).isEqualTo(3);
        long assignmentProblems = migrationDb.queryForObject("SELECT COUNT(*) FROM assignment_problem", Long.class);
        Flyway versionFive = Flyway.configure().dataSource(migrationUrl, username, password)
                .locations("classpath:db/migration").target("5").load();
        assertThat(versionFive.migrate().migrationsExecuted).isEqualTo(1);
        migrationDb.update("""
                INSERT INTO submission(user_id, problem_id, language, code, status, created_at)
                VALUES (1, 1, 'python', 'print(0)', 'WA', '2026-01-01 00:00:00'),
                       (1, 1, 'python', 'print(sum(map(int,input().split())))', 'AC', '2026-01-01 00:00:01')
                """);
        Flyway after = Flyway.configure().dataSource(migrationUrl, username, password)
                .locations("classpath:db/migration").load();
        assertThat(after.migrate().migrationsExecuted).isEqualTo(2);
        assertThat(after.info().current().getVersion().getVersion()).isEqualTo("7");
        assertThat(migrationDb.queryForObject("SELECT title FROM problem WHERE id=1", String.class))
                .isEqualTo("retained before V2");
        assertThat(migrationDb.queryForObject("SELECT COUNT(*) FROM course", Long.class)).isPositive();
        assertThat(migrationDb.queryForObject("SELECT COUNT(*) FROM assignment_problem", Long.class))
                .isEqualTo(assignmentProblems);
        assertThat(migrationDb.queryForObject("SELECT COUNT(*) FROM reference_solution", Long.class)).isZero();
        assertThat(migrationDb.queryForList("SELECT status FROM submission ORDER BY created_at,id", String.class))
                .containsExactly("WA", "AC");
        assertThat(migrationDb.queryForObject("SELECT COUNT(*) FROM ai_mistake_analysis", Long.class)).isZero();
        assertThat(migrationDb.queryForObject("SELECT attempts FROM ai_call_budget WHERE scope='real'", Integer.class))
                .isZero();
        assertThat(migrationDb.queryForObject("SELECT user_id FROM admin_authority WHERE singleton_id=1", Long.class))
                .isEqualTo(migrationDb.queryForObject("SELECT id FROM app_user WHERE username='admin'", Long.class));

        Account learner = newAccount("STUDENT");
        long[] ids = new long[1];
        transactions.executeWithoutResult(status -> {
            ids[0] = submissions.create(new SubmissionCreateRequest(1L, CORRECT, "python", null), learner.id()).id();
            assertThat(count("SELECT COUNT(*) FROM judge_job WHERE submission_id=?", ids[0])).isEqualTo(1);
            assertThat(count("SELECT COUNT(*) FROM outbox_event WHERE aggregate_id=? AND event_type='CODE_JUDGE'", ids[0])).isEqualTo(1);
            status.setRollbackOnly();
        });
        assertThat(count("SELECT COUNT(*) FROM submission WHERE id=?", ids[0])).isZero();
        assertThat(count("SELECT COUNT(*) FROM judge_job WHERE submission_id=?", ids[0])).isZero();
        assertThat(count("SELECT COUNT(*) FROM outbox_event WHERE aggregate_id=?", ids[0])).isZero();
        assertThat(statusCache.getStatus(ids[0])).isNull();
        System.out.printf("PASS MySQL Flyway V1→V4→V5→V6→V7 retained data and WA/AC; rollback removed submission/job/outbox id=%d%n", ids[0]);
    }

    /** 真实 Redis 限流：验证并发自增原子性、TTL、HTTP 429 与 Retry-After 以及窗口过期后的重置。 */
    @Test
    void realRedisCounterIsAtomicAndHttpLimitExpires() throws Exception {
        Account learner = newAccount("STUDENT");
        String token = login(learner.username());
        try (var pool = Executors.newFixedThreadPool(4)) {
            var tasks = new ArrayList<Future<Long>>();
            for (int i = 0; i < 10; i++) tasks.add(pool.submit(() -> statusCache.incrementRateLimit(learner.id(), 30).count()));
            var counts = new ArrayList<Long>();
            for (var task : tasks) counts.add(task.get(10, TimeUnit.SECONDS));
            assertThat(counts).containsExactlyInAnyOrder(1L, 2L, 3L, 4L, 5L, 6L, 7L, 8L, 9L, 10L);
        }
        String rate = "oj:rate:submission:" + learner.id();
        assertThat(redis.getExpire(rate)).isBetween(1L, 30L);
        response(postJson("/api/submissions", token, Map.of("problemId", 1, "code", CORRECT)), 429)
                .andExpect(header().exists("Retry-After"));
        redis.expire(rate, Duration.ofSeconds(1));
        await("rate key expires", () -> redis.hasKey(rate), Boolean.FALSE::equals);
        assertThat(statusCache.incrementRateLimit(learner.id(), 30).count()).isEqualTo(1);
        System.out.println("PASS Redis 10 atomic concurrent increments, TTL, real HTTP 429 and expired-window reset");
    }

    /** 消息与缓存可靠性：验证 RabbitMQ 确认与重复投递收敛、Redis 状态回填、Mongo 幂等写入与诊断脱敏。 */
    @Test
    void realWorkerRabbitAckRedisRefillAndMongoIdempotency() throws Exception {
        Account learner = newAccount("STUDENT");
        String student = login(learner.username());
        String other = login(newAccount("STUDENT").username());
        long id = submit(student, 1, null, CORRECT);
        waitForVerdict(student, id, "AC");
        String queue = RabbitConfig.QUEUE;
        int consumers = rabbit.execute(channel -> channel.queueDeclarePassive(queue).getConsumerCount());
        assertThat(consumers).isPositive();
        long job = db.queryForObject("SELECT id FROM judge_job WHERE submission_id=?", Long.class, id);
        String payload = db.queryForObject("SELECT payload FROM outbox_event WHERE aggregate_id=? AND event_type='CODE_JUDGE'",
                String.class, id);
        long before = await("management counts ACK", this::acknowledgements, n -> n > 0);
        CorrelationData confirmation = new CorrelationData("verify-duplicate-" + suffix());
        rabbit.convertAndSend(RabbitConfig.EXCHANGE, RabbitConfig.ROUTING_KEY, json.readValue(payload, Map.class), confirmation);
        assertThat(confirmation.getFuture().get(8, TimeUnit.SECONDS).isAck()).isTrue();
        assertThat(confirmation.getReturned()).isNull();
        long after = await("duplicate delivery acknowledged", this::acknowledgements, n -> n > before);
        assertThat(db.queryForObject("SELECT version FROM judge_job WHERE id=?", Long.class, job)).isEqualTo(2L);
        String executionToken = db.queryForObject("SELECT execution_token FROM judge_job WHERE id=?", String.class, job);
        String serviceToken = System.getenv("JUDGE_SERVICE_TOKEN");
        String resultUrl = "/api/internal/judge/jobs/" + job + "/result";
        JsonNode repeat = data(mvc.perform(post(resultUrl).header("X-Judge-Token", serviceToken)
                .contentType("application/json").content(json.writeValueAsString(
                        Map.of("jobId", job, "executionToken", executionToken, "status", "AC")))));
        assertThat(repeat.path("duplicate").asBoolean()).isTrue();
        response(mvc.perform(post(resultUrl).header("X-Judge-Token", serviceToken)
                .contentType("application/json").content(json.writeValueAsString(
                        Map.of("jobId", job, "executionToken", UUID.randomUUID().toString(), "status", "WA")))), 409);
        assertThat(count("SELECT COUNT(*) FROM outbox_event WHERE aggregate_id=? AND event_type='CODE_JUDGE' AND status='SENT'", id))
                .isEqualTo(1);

        String key = "oj:submission:" + id + ":status";
        assertThat(redis.getExpire(key)).isBetween(1L, 600L);
        transactions.executeWithoutResult(status -> statusCache.putStatusAfterCommit(id, "RUNNING", 1));
        assertThat(statusCache.getStatus(id).get("status")).isEqualTo("AC");
        redis.expire(key, Duration.ofSeconds(1));
        await("cache TTL expired", () -> redis.hasKey(key), Boolean.FALSE::equals);
        response(getJson("/api/submissions/" + id, other), 403);
        assertThat(redis.hasKey(key)).isFalse();
        assertThat(getData("/api/submissions/" + id, student).path("status").asText()).isEqualTo("AC");
        assertThat(statusCache.getStatus(id)).containsEntry("status", "AC");
        assertThat(redis.getExpire(key)).isBetween(1L, 600L);

        String diagnosis = db.queryForObject("SELECT payload FROM outbox_event WHERE aggregate_id=? AND event_type='JUDGE_DIAGNOSTICS'",
                String.class, id);
        var query = new Document("submissionId", id);
        var collection = mongo.getCollection("judge_diagnostics");
        Document stored = await("Mongo diagnostic", () -> collection.find(query).first(), java.util.Objects::nonNull);
        assertThat(stored.getString("judgeResult")).isEqualTo("AC");
        assertThat(stored.getList("testCases", Document.class)).hasSize(3);
        assertThat(collection.listIndexes().into(new ArrayList<>())).anyMatch(
                idx -> Boolean.TRUE.equals(idx.getBoolean("unique")) && idx.get("key", Document.class).containsKey("submissionId"));
        var report = json.readValue(diagnosis, JudgeOutbox.Diagnostics.class);
        diagnostics.save(report);
        diagnostics.save(report);
        assertThat(collection.countDocuments(query)).isEqualTo(1);
        assertThat(collection.find(query).first().get("_id")).isEqualTo(stored.get("_id"));
        JsonNode studentReport = getData("/api/submissions/" + id + "/diagnostics", student);
        assertThat(studentReport.path("testCases").size()).isEqualTo(1);
        response(getJson("/api/submissions/" + id + "/diagnostics", other), 403);
        System.out.printf("PASS RabbitMQ route/confirm/ACK=%d→%d duplicate converged; Redis refill; Mongo document unique, public=1/3 submission=%d job=%d%n",
                before, after, id, job);
    }

    /** 查询 RabbitMQ 管理接口获取队列累计 ACK 数，用于确认消息已被消费确认。 */
    private long acknowledgements() {
        String auth = System.getenv("OJ_IT_RABBIT_USER") + ":" + System.getenv("OJ_IT_RABBIT_PASSWORD");
        var request = HttpRequest.newBuilder(URI.create("http://" + System.getenv("OJ_IT_RABBIT")
                        + ":15672/api/queues/%2F/" + RabbitConfig.QUEUE))
                .timeout(Duration.ofSeconds(5))
                .header("Authorization", "Basic " + Base64.getEncoder().encodeToString(auth.getBytes(StandardCharsets.UTF_8)))
                .build();
        try {
            var answer = HttpClient.newHttpClient().send(request, HttpResponse.BodyHandlers.ofString());
            if (answer.statusCode() != 200) throw new IllegalStateException("RabbitMQ management HTTP " + answer.statusCode());
            return json.readTree(answer.body()).path("message_stats").path("ack").asLong();
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException(e);
        } catch (java.io.IOException e) {
            throw new IllegalStateException(e);
        }
    }

    /** 执行带参数的 COUNT 查询并返回数值结果。 */
    private long count(String query, Object... params) {
        return db.queryForObject(query, Long.class, params);
    }

    /** 创建指定角色的随机测试账号并返回账号 ID 与用户名。 */
    private Account newAccount(String role) {
        String name = "verify-" + suffix();
        db.update("INSERT INTO app_user(username,password_hash,display_name,role,status) VALUES(?,?,?,?, 'ACTIVE')",
                name, encoder.encode("123456"), name, role);
        return new Account(db.queryForObject("SELECT id FROM app_user WHERE username=?", Long.class, name), name);
    }

    /** 测试账号信息（ID 与用户名）。 */
    private record Account(long id, String username) {}

    /** 生成 8 位随机后缀，避免测试数据名称冲突。 */
    private static String suffix() {
        return UUID.randomUUID().toString().substring(0, 8);
    }

    /** 构造包含样例与隐藏用例的题目请求体。 */
    private Map<String, Object> problem(String title, String visibility) {
        return Map.of("title", title, "statement", "输入两整数，输出其和", "visibility", visibility, "difficulty", 1,
                "tags", List.of("JUnit"), "samples", List.of(Map.of("input", "1 2", "output", "3")),
                "hiddenTestCases", List.of(Map.of("input", "51 2", "output", "53")));
    }

    /** 提交代码并断言初始状态为 PENDING，返回提交 ID。 */
    private long submit(String token, long problem, Long assignment, String code) throws Exception {
        Map<String, Object> body = new java.util.LinkedHashMap<>(Map.of("problemId", problem, "code", code));
        if (assignment != null) body.put("assignmentId", assignment);
        JsonNode item = data(postJson("/api/submissions", token, body));
        assertThat(item.path("status").asText()).isEqualTo("PENDING");
        return item.path("id").asLong();
    }

    /** 轮询等待提交进入终态并断言判题结果，同时确认诊断 Outbox 事件已发送。 */
    private JsonNode waitForVerdict(String token, long id, String verdict) {
        JsonNode detail = await("terminal submission " + id, () -> {
            try {
                return getData("/api/submissions/" + id, token);
            } catch (Exception e) {
                throw new IllegalStateException(e);
            }
        }, data -> !List.of("RUNNING", "PENDING").contains(data.path("status").asText()));
        assertThat(detail.path("status").asText()).isEqualTo(verdict);
        await("diagnostic outbox sent for " + id, () -> count(
                "SELECT COUNT(*) FROM outbox_event WHERE aggregate_id=? AND event_type='JUDGE_DIAGNOSTICS' AND status='SENT'", id),
                count -> count == 1L);
        return detail;
    }

    /** 在超时时间内轮询数据源直到满足条件，超时则抛出断言错误。 */
    private <T> T await(String purpose, Supplier<T> source, Predicate<T> ready) {
        long deadline = System.nanoTime() + Duration.ofSeconds(40).toNanos();
        T value;
        do {
            value = source.get();
            if (ready.test(value)) return value;
            try {
                Thread.sleep(220);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                throw new AssertionError(purpose, e);
            }
        } while (System.nanoTime() < deadline);
        throw new AssertionError(purpose + " timed out: " + value);
    }

    /** 使用默认测试密码登录并返回访问令牌。 */
    private String login(String username) throws Exception {
        return data(mvc.perform(post("/api/auth/login").contentType("application/json")
                .content(json.writeValueAsString(Map.of("username", username, "password", "123456"))))).path("token").asText();
    }

    /** 将访问令牌拼装为 Bearer 认证头。 */
    private String bearer(String token) {
        return "Bearer " + token;
    }

    /** 发送带 JSON 请求体和 Bearer 认证的 POST 请求。 */
    private ResultActions postJson(String path, String token, Map<String, ?> body) throws Exception {
        return mvc.perform(post(path).header("Authorization", bearer(token)).contentType("application/json")
                .content(json.writeValueAsString(body)));
    }

    /** 发送带 Bearer 认证的 GET 请求。 */
    private ResultActions getJson(String path, String token) throws Exception {
        return mvc.perform(get(path).header("Authorization", bearer(token)));
    }

    /** 断言响应状态码与统一 code 包装字段（200 对应 code=0）。 */
    private ResultActions response(ResultActions response, int code) throws Exception {
        return response.andExpect(status().is(code)).andExpect(jsonPath("$.code").value(code == 200 ? 0 : code));
    }

    /** 断言响应成功并提取标准响应中的 data 字段。 */
    private JsonNode data(ResultActions response) throws Exception {
        return json.readTree(response(response, 200).andReturn().getResponse().getContentAsByteArray()).path("data");
    }

    /** 发送 GET 请求并提取标准响应中的 data 字段。 */
    private JsonNode getData(String path, String token) throws Exception {
        return data(getJson(path, token));
    }
}
