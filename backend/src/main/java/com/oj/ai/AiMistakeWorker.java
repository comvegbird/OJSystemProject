package com.oj.ai;

import com.oj.mapper.UserMapper;
import com.oj.service.AuthService.ApiException;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import java.util.concurrent.TimeUnit;

@Component
public class AiMistakeWorker {
    private static final Logger LOG = LoggerFactory.getLogger(AiMistakeWorker.class);
    private final AiAnalysisStore store;
    private final AiContext context;
    private final AiProperties settings;
    private final AiContract contract;
    private final ModelClient model;
    private final MistakeService mistakes;
    private final UserMapper users;
    private final com.oj.mapper.SubmissionMapper submissions;

    public AiMistakeWorker(AiAnalysisStore store, AiContext context, AiProperties settings, AiContract contract,
                           ModelClient model, MistakeService mistakes, UserMapper users,
                           com.oj.mapper.SubmissionMapper submissions) {
        this.store = store;
        this.context = context;
        this.settings = settings;
        this.contract = contract;
        this.model = model;
        this.mistakes = mistakes;
        this.users = users;
        this.submissions = submissions;
    }

    @Scheduled(fixedDelay = 1500, scheduler = "aiMistakeScheduler")
    void poll() {
        if (!settings.available()) return;
        try {
            store.expire(context.configHash(), AiContract.VERSION);
            var job = store.claim(context.configHash(), AiContract.VERSION,
                    (long) settings.timeoutSeconds() * (1 + settings.maxRetries()) + 30);
            if (job != null) process(job);
        } catch (RuntimeException e) {
            LOG.warn("AI_MISTAKE_QUEUE status=STORE_UNAVAILABLE type={}", e.getClass().getSimpleName());
        }
    }

    private void process(AiAnalysisStore.Job job) {
        try {
            // 排队期间账号权限或题目内容可能变化，调用模型前重新鉴权并核对输入摘要。
            var storedAttempt = submissions.findById(job.submissionId());
            var user = users.findById(storedAttempt.getUserId());
            if (user == null || !"ACTIVE".equals(user.getStatus()) || !"STUDENT".equals(user.getRole())) {
                store.finish(job, null, "ACCESS_REVOKED");
                return;
            }
            var attempt = mistakes.requireFailure(user.getId(), job.submissionId());
            var prepared = context.prepare(attempt, mistakes.requireVisibleProblem(user.getId(), attempt.getProblemId()));
            if (!job.inputHash().equals(prepared.hash())) {
                store.finish(job, null, "INPUT_CHANGED");
                return;
            }
            String status = "BUDGET_EXHAUSTED";
            for (int i = 0; i <= settings.maxRetries(); i++) {
                // 每次重试也会消耗预算，必须先预留该学生的独立额度才能调用模型。
                var call = store.reserveCall(job, user.getId(), settings);
                if (call == null) {
                    status = "BUDGET_EXHAUSTED";
                    break;
                }
                long started = System.nanoTime();
                var reply = model.call(prepared.input());
                long elapsed = TimeUnit.NANOSECONDS.toMillis(System.nanoTime() - started);
                var result = reply.content() != null && !context.containsPrivateText(reply.content())
                        && !context.containsLocalSecret(reply.content())
                        ? contract.validatedReply(reply.content(), prepared) : null;
                status = reply.content() != null && result == null ? "SCHEMA_REJECTED" : reply.status();
                var cost = reply.usage().estimate(settings);
                store.recordCall(call, reply.usage(), elapsed, status, cost);
                LOG.info("AI_MODEL_CALL id={} scope={} provider={} model={} input_tokens={} cached_tokens={} output_tokens={} elapsed_ms={} status={} estimated_usd={}",
                        call, settings.scope(), settings.provider(), settings.model(), reply.usage().input(),
                        reply.usage().cached(), reply.usage().output(), elapsed, status, cost);
                if (result != null) {
                    store.finish(job, result.toString(), null);
                    return;
                }
                if (!reply.retryable()) break;
            }
            store.finish(job, null, status);
        } catch (ApiException e) {
            store.finish(job, null, e.getStatus() == 422 ? "INPUT_REJECTED" : "ACCESS_REVOKED");
        } catch (RuntimeException e) {
            LOG.warn("AI_MISTAKE_JOB id={} status=INTERNAL_ERROR type={}", job.id(), e.getClass().getSimpleName());
            store.finish(job, null, "INTERNAL_ERROR");
        }
    }
}
