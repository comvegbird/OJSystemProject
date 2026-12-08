ARG BACKEND_IMAGE
FROM ${BACKEND_IMAGE} AS base
FROM maven:3.9.9-eclipse-temurin-21 AS probe
WORKDIR /probe
COPY --from=base /app/app.jar .
COPY deploy/w2-closeout/OutboxProbe.java .
RUN jar xf app.jar BOOT-INF/lib BOOT-INF/classes && \
    javac -cp 'BOOT-INF/classes:BOOT-INF/lib/*' -d BOOT-INF/classes OutboxProbe.java && \
    jar uf app.jar BOOT-INF/classes/com/oj/outbox/OutboxProbe.class
FROM base
COPY --from=probe /probe/app.jar /app/app.jar
