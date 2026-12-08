FROM maven:3.9.9-eclipse-temurin-21 AS source
WORKDIR /build
COPY backend/pom.xml .
COPY backend/.mvn .mvn
RUN mvn -q -s .mvn/settings.xml -Pintegration -DskipTests dependency:go-offline
COPY backend/src ./src
COPY docs/W2/contracts /docs/W2/contracts

FROM source AS test-runner
CMD ["mvn", "-B", "-ntp", "-s", ".mvn/settings.xml", "-Pintegration", "clean", "verify"]

FROM source AS build
RUN mvn -q -s .mvn/settings.xml -DskipTests package

FROM eclipse-temurin:21.0.13.1_2-jre-noble
RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY --from=build /build/target/oj-system-0.2.0-SNAPSHOT.jar /app/app.jar
COPY frontend/student /app/frontend/student
COPY frontend/shared /app/frontend/shared
COPY frontend/teacher /app/frontend/teacher
COPY frontend/admin /app/frontend/admin
EXPOSE 8080
ENTRYPOINT ["java", "-jar", "/app/app.jar"]
