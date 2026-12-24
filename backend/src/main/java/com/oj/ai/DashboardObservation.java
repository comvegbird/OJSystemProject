package com.oj.ai;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.oj.service.AuthService.ApiException;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.support.TransactionTemplate;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;

@Service
public class DashboardObservation {
    private static final String PROMPT = """
        你是算法课助教。仅输出 JSON 对象 {"advice":"教学观察和课堂建议"}。
        输入为近七天按日汇总的提交和通过次数、各班活跃人数与总人数、错误次数最多的五题（按次数降序）。
        用不超过150字中文给出一个有数据支持的发现和可执行的课堂练习建议。
        只按易错题排名称呼题目，不猜测题名、学生身份、知识点或具体代码，不把提交次数当人数。
        """;
    private final JdbcClient db;
    private final ModelClient model;
    private final ObjectMapper json;
    private final AiProperties config;
    private final TransactionTemplate tx;
    private final AiContext context;

    public DashboardObservation(JdbcClient db,ModelClient model,ObjectMapper json,AiProperties config,
                                TransactionTemplate tx,AiContext context) {
        this.db=db; this.model=model; this.json=json; this.config=config; this.tx=tx; this.context=context;
    }

    record Snapshot(String key,String input) {}
    public record State(String advice,boolean available) {}

    // Allow only aggregate fields through, even if the dashboard later gains student-level data.
    Snapshot snapshot(Map<String,Object> data) {
        var payload=json.createObjectNode();
        payload.put("today",data.get("today").toString());
        for (String group:List.of("daily","activity","errors")) {
            var array=payload.putArray(group);
            var keys=switch(group) {
                case "daily" -> List.of("dayKey","attempts","accepted","judged");
                case "activity" -> List.of("students","active");
                default -> List.of("mistakes","affected","wa","tle","mle","runtimeErrors","ce");
            };
            for (Object row:(List<?>)data.get(group)) {
                var item=array.addObject();
                for (String field:keys) item.set(field,json.valueToTree(((Map<?,?>)row).get(field)));
            }
        }
        String input=payload.toString();
        try {
            String identity=config.provider()+config.model()+PROMPT+input;
            byte[] digest=MessageDigest.getInstance("SHA-256").digest(identity.getBytes(StandardCharsets.UTF_8));
            return new Snapshot(HexFormat.of().formatHex(digest),input);
        } catch (java.security.NoSuchAlgorithmException e) { throw new IllegalStateException(e); }
    }

    public State read(long teacher,Map<String,Object> data) {
        String key=snapshot(data).key();
        String advice=db.sql("SELECT advice FROM dashboard_observation WHERE teacher_id=:id AND snapshot_key=:key AND advice IS NOT NULL")
            .param("id",teacher).param("key",key).query(String.class).optional().orElse(null);
        boolean available=config.available() && db.sql("SELECT COUNT(*) FROM ai_call_budget WHERE scope=:scope AND attempts<:limit")
            .param("scope",config.scope()).param("limit",config.callLimit()).query(Integer.class).single()>0;
        return new State(advice,available);
    }

    public String generate(long teacher,Map<String,Object> data) {
        if (((List<?>)data.get("daily")).isEmpty()) throw new ApiException(400,"近期没有正式提交");
        if (!config.available()) throw new ApiException(503,"AI 服务未启用");
        var snap=snapshot(data);
        if (ModelClient.byteLength(snap.input())>ModelClient.MAX_MESSAGE_BYTES) throw new ApiException(400,"统计数据过长");
        String cached=tx.execute(status->{
            db.sql("INSERT IGNORE INTO dashboard_observation VALUES(:id,:key,NULL,'2000-01-01')")
                .param("id",teacher).param("key",snap.key()).update();
            var row=db.sql("""
                SELECT snapshot_key,advice,requested_at>UTC_TIMESTAMP(3)-INTERVAL 130 SECOND busy
                FROM dashboard_observation WHERE teacher_id=:id FOR UPDATE
                """).param("id",teacher).query().singleRow();
            if (snap.key().equals(row.get("snapshot_key")) && row.get("advice")!=null) return row.get("advice").toString();
            if (((Number)row.get("busy")).intValue()==1)
                throw new ApiException(429,"正在生成观察，请稍后刷新");
            if (db.sql("UPDATE ai_call_budget SET attempts=attempts+1 WHERE scope=:scope AND attempts<:limit")
                .param("scope",config.scope()).param("limit",config.callLimit()).update()==0)
                throw new ApiException(429,"AI 调用额度已用完");
            db.sql("UPDATE dashboard_observation SET requested_at=UTC_TIMESTAMP(3) WHERE teacher_id=:id")
                .param("id",teacher).update();
            return null;
        });
        if (cached!=null) return cached;
        try {
            String content=model.call(snap.input(),PROMPT).content();
            if (content==null || context.containsPrivateText(content) || context.containsLocalSecret(content))
                throw new ApiException(503,"AI 暂不可用");
            String advice;
            try { advice=json.readTree(content).path("advice").asText("").strip(); }
            catch (Exception e) { throw new ApiException(503,"AI 返回格式异常"); }
            if (advice.isBlank() || advice.length()>600) throw new ApiException(503,"AI 返回格式异常");
            db.sql("UPDATE dashboard_observation SET snapshot_key=:key,advice=:text,requested_at='2000-01-01' WHERE teacher_id=:id")
                .param("text",advice).param("id",teacher).param("key",snap.key()).update();
            return advice;
        } catch (RuntimeException e) {
            db.sql("UPDATE dashboard_observation SET requested_at='2000-01-01' WHERE teacher_id=:id")
                .param("id",teacher).update();
            throw e;
        }
    }
}
