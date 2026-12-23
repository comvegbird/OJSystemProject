package com.oj.ai;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import java.util.List;
import java.util.Map;
import static org.assertj.core.api.Assertions.assertThat;

class DashboardObservationTest {
    private final DashboardObservation service=new DashboardObservation(null,null,new ObjectMapper(),
        new AiProperties(true,"mock","http://localhost","test",null,10,1024,0,0,10),null,null);

    private Map<String,Object> data(int attempts,String name) {
        return Map.of("today","2026-12-22",
            "daily",List.of(Map.of("dayKey","2026-12-21","attempts",attempts,"accepted",1,"judged",attempts)),
            "activity",List.of(Map.of("classId",4,"name",name,"students",25,"active",1)),
            "errors",List.of(Map.of("assignmentId",12,"problemId",3,"title","private","source","secret","wa",1)));
    }

    @Test
    void onlyAggregatesAreShared() {
        // 即使首页新增姓名、题名或代码字段，模型输入也只取允许的统计字段。
        var input=service.snapshot(data(2,"student")).input();
        assertThat(input).contains("\"attempts\":2","\"wa\":1")
            .doesNotContain("classId","assignmentId","problemId","private","secret","\"name\"");
    }

    @Test
    void cacheTracksStatisticsOnly() {
        var original=service.snapshot(data(2,"A"));
        assertThat(service.snapshot(data(2,"B"))).isEqualTo(original);
        assertThat(service.snapshot(data(3,"A")).key()).isNotEqualTo(original.key());
    }
}
