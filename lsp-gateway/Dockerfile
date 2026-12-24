FROM eclipse-temurin:21.0.13.1_2-jre-noble

ENV DEBIAN_FRONTEND=noninteractive \
    JAVA_HOME=/opt/java/openjdk \
    JDTLS_HOME=/opt/jdtls \
    BACKEND_URL=http://backend:8080/api \
    LSP_GATEWAY_PORT=8765

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        python3 python3-pip clangd g++ gcc libc6-dev \
        ca-certificates curl \
    && rm -rf /var/lib/apt/lists/*

RUN pip3 install --no-cache-dir --break-system-packages \
        websockets==12.0 \
        jedi-language-server==0.47.0

RUN mkdir -p /opt/jdtls \
    && curl -fsSL --retry 5 --retry-delay 2 --retry-all-errors \
       https://download.eclipse.org/jdtls/milestones/1.47.0/jdt-language-server-1.47.0-202505151856.tar.gz \
       | tar -xz -C /opt/jdtls

WORKDIR /app
COPY gateway.py /app/gateway.py
EXPOSE 8765
CMD ["python3", "/app/gateway.py"]
