FROM maven:3.9.9-eclipse-temurin-21 AS build
WORKDIR /build
COPY backend/pom.xml .
COPY backend/.mvn .mvn
RUN mvn -q -s .mvn/settings.xml -DskipTests dependency:go-offline
COPY backend/src ./src
RUN mvn -q -s .mvn/settings.xml -DskipTests package

FROM eclipse-temurin:21-jre
RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY --from=build /build/target/oj-system-0.2.0-SNAPSHOT.jar /app/app.jar
COPY frontend/student /app/frontend/student
COPY frontend/shared /app/frontend/shared
EXPOSE 8080
ENTRYPOINT ["java", "-jar", "/app/app.jar"]
