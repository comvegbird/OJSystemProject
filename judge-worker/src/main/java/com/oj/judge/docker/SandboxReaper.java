package com.oj.judge.docker;

import com.github.dockerjava.api.DockerClient;
import com.github.dockerjava.api.command.InspectContainerResponse;
import com.github.dockerjava.api.exception.NotFoundException;
import com.github.dockerjava.api.model.Container;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import java.util.List;

@Component
public class SandboxReaper {
    private static final Logger log = LoggerFactory.getLogger(SandboxReaper.class);
    private final DockerClient docker;
    private final String sandboxScope;

    public SandboxReaper(DockerClient docker,
                         @Value("${app.sandbox-scope:oj}") String sandboxScope) {
        this.docker = docker;
        this.sandboxScope = sandboxScope;
    }

    @Scheduled(fixedDelayString = "${app.sandbox-reap-ms:30000}")
    public void cleanExpiredSandboxes() {
        try {
            long now = System.currentTimeMillis() / 1000L;
            List<Container> containers = docker.listContainersCmd()
                    .withShowAll(true)
                    .withLabelFilter(List.of(DockerExecutor.SCOPE_LABEL + "=" + sandboxScope))
                    .exec();
            for (Container container : containers) {
                try {
                    InspectContainerResponse inspected = docker.inspectContainerCmd(container.getId()).exec();
                    String expiration = inspected.getConfig().getLabels() == null
                            ? null : inspected.getConfig().getLabels().get(DockerExecutor.EXPIRATION_LABEL);
                    if (expiration == null || Long.parseLong(expiration) > now) continue;
                    docker.removeContainerCmd(container.getId()).withForce(true).withRemoveVolumes(true).exec();
                } catch (NotFoundException ignored) {
                } catch (Exception e) {
                    log.warn("Could not clean expired judge sandbox {}: {}", container.getId(), e.getMessage());
                }
            }
        } catch (Exception e) {
            log.warn("Could not clean expired judge sandboxes", e);
        }
    }
}
