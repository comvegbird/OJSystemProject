package com.oj.judge.config;

import org.springframework.amqp.core.*;
import org.springframework.amqp.rabbit.config.SimpleRabbitListenerContainerFactory;
import org.springframework.amqp.rabbit.connection.ConnectionFactory;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class RabbitConfig {
    public static final String EXCHANGE = "oj.judge.exchange";
    public static final String QUEUE = "oj.judge.queue";
    public static final String ROUTING_KEY = "judge.execute";
    public static final String DLX = "oj.judge.dlx";
    public static final String DLQ = "oj.judge.dlq";
    public static final String DLQ_ROUTING_KEY = "judge.failed";

    @Bean
    DirectExchange judgeExchange() {
        return ExchangeBuilder.directExchange(EXCHANGE).durable(true).build();
    }

    @Bean
    Queue judgeQueue() {
        return QueueBuilder.durable(QUEUE)
                .deadLetterExchange(DLX)
                .deadLetterRoutingKey(DLQ_ROUTING_KEY)
                .build();
    }

    @Bean
    Binding judgeBinding() {
        return BindingBuilder.bind(judgeQueue()).to(judgeExchange()).with(ROUTING_KEY);
    }

    @Bean
    DirectExchange judgeDlx() {
        return ExchangeBuilder.directExchange(DLX).durable(true).build();
    }

    @Bean
    Queue judgeDlq() {
        return QueueBuilder.durable(DLQ).build();
    }

    @Bean
    Binding dlqBinding() {
        return BindingBuilder.bind(judgeDlq()).to(judgeDlx()).with(DLQ_ROUTING_KEY);
    }

    @Bean
    SimpleRabbitListenerContainerFactory judgeListenerContainerFactory(
            ConnectionFactory connectionFactory,
            @Value("${app.prefetch:1}") int prefetch) {
        SimpleRabbitListenerContainerFactory factory = new SimpleRabbitListenerContainerFactory();
        factory.setConnectionFactory(connectionFactory);
        // Keep the listener payload as raw bytes; the worker parses JudgeMessage
        // itself so malformed JSON follows our reject/DLQ path.
        factory.setMessageConverter(null);
        factory.setAcknowledgeMode(AcknowledgeMode.MANUAL);
        factory.setPrefetchCount(prefetch);
        factory.setDefaultRequeueRejected(false);
        return factory;
    }
}
