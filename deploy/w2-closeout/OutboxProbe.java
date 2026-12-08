package com.oj.outbox;

import com.oj.entity.OutboxEvent;
import org.apache.ibatis.executor.Executor;
import org.apache.ibatis.mapping.MappedStatement;
import org.apache.ibatis.plugin.Interceptor;
import org.apache.ibatis.plugin.Intercepts;
import org.apache.ibatis.plugin.Invocation;
import org.apache.ibatis.plugin.Signature;
import org.apache.ibatis.session.ResultHandler;
import org.apache.ibatis.session.RowBounds;
import org.springframework.stereotype.Component;

import java.util.List;
import java.util.Map;

// Compiled only into the closeout image, never into the standard application image.
@Component
@Intercepts({
        @Signature(type = Executor.class, method = "query",
                args = {MappedStatement.class, Object.class, RowBounds.class, ResultHandler.class}),
        @Signature(type = Executor.class, method = "update", args = {MappedStatement.class, Object.class})
})
public class OutboxProbe implements Interceptor {
    private static final String MAPPER = "com.oj.mapper.OutboxEventMapper.";

    @Override
    public Object intercept(Invocation invocation) throws Throwable {
        String statement = ((MappedStatement) invocation.getArgs()[0]).getId();
        if (statement.equals(MAPPER + "findClaimed")) {
            var result = (List<?>) invocation.proceed();
            if (!result.isEmpty()) {
                OutboxEvent event = (OutboxEvent) result.getFirst();
                log("claimed", event.getId(), event.getAggregateId(), event.getEventType());
                if (event.getEventType().equals("CODE_JUDGE")) pause("claimed", event.getId());
            }
            return result;
        }
        if (statement.equals(MAPPER + "markSent")) {
            var args = (Map<?, ?>) invocation.getArgs()[1];
            Object id = args.get("id");
            // CODE_JUDGE reaches this statement only after ACK with no mandatory return.
            log("mark_enter", id, "-", "-");
            pause("mark_enter", id);
            Object result = invocation.proceed();
            log("mark_exit", id, "-", result);
            return result;
        }
        return invocation.proceed();
    }

    private void pause(String stage, Object id) throws InterruptedException {
        if (stage.equals(System.getenv("W2_OUTBOX_PAUSE")) && id.toString().equals(System.getenv("W2_OUTBOX_EVENT"))) {
            log("paused_" + stage, id, "-", "-");
            Thread.sleep(75_000);
        }
    }

    private void log(String stage, Object id, Object aggregate, Object info) {
        System.out.printf("W2_OUTBOX %s %s %s %s %s%n", stage, id, aggregate, info, System.currentTimeMillis());
    }
}
