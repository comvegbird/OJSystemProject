package com.oj.config;

import org.springframework.context.annotation.Configuration;
import org.springframework.web.servlet.config.annotation.ResourceHandlerRegistry;
import org.springframework.web.servlet.config.annotation.ViewControllerRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;

@Configuration
public class WebConfig implements WebMvcConfigurer {
    @Override
    public void addViewControllers(ViewControllerRegistry registry) {
        registry.addRedirectViewController("/", "/ui/");
        registry.addViewController("/ui/").setViewName("forward:/ui/index.html");
        registry.addRedirectViewController("/ui/teacher", "/ui/teacher/");
        registry.addRedirectViewController("/ui/admin", "/ui/admin/");
        registry.addViewController("/ui/teacher/").setViewName("forward:/ui/teacher/index.html");
        registry.addViewController("/ui/admin/").setViewName("forward:/ui/admin/index.html");
    }

    @Override
    public void addResourceHandlers(ResourceHandlerRegistry registry) {
        registry.addResourceHandler("/ui/**")
                .addResourceLocations("file:./frontend/student/");
        registry.addResourceHandler("/assets/**")
                .addResourceLocations("file:./frontend/shared/");
        registry.addResourceHandler("/ui/teacher/**")
                .addResourceLocations("file:./frontend/teacher/");
        registry.addResourceHandler("/ui/admin/**")
                .addResourceLocations("file:./frontend/admin/");
    }
}
