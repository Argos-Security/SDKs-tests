package com.argos.test.spring;

import com.argossecops.argos.ArgosClient;
import com.argossecops.argos.middleware.ArgosSpringInterceptor;
import com.argossecops.argos.middleware.MiddlewareConfig;
import org.springframework.context.annotation.ComponentScan;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.servlet.config.annotation.EnableWebMvc;
import org.springframework.web.servlet.config.annotation.InterceptorRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;

@Configuration
@EnableWebMvc
@ComponentScan(basePackages = "com.argos.test.spring")
public class WebConfig implements WebMvcConfigurer {
    private static ArgosClient client;

    static void setClient(ArgosClient argosClient) {
        client = argosClient;
    }

    @Override
    public void addInterceptors(InterceptorRegistry registry) {
        MiddlewareConfig config = new MiddlewareConfig();
        config.setMode("sync");
        registry.addInterceptor(new ArgosSpringInterceptor(client, config)).addPathPatterns("/**");
    }
}
