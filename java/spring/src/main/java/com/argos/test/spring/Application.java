package com.argos.test.spring;

import com.argossecops.argos.ArgosClient;
import com.argossecops.argos.ArgosConfig;
import com.argossecops.argos.middleware.ArgosServletFilter;
import com.argossecops.argos.middleware.MiddlewareConfig;
import org.apache.catalina.Context;
import org.apache.catalina.Wrapper;
import org.apache.catalina.startup.Tomcat;
import org.apache.tomcat.util.descriptor.web.FilterDef;
import org.apache.tomcat.util.descriptor.web.FilterMap;
import org.springframework.web.servlet.DispatcherServlet;

import java.io.File;
import java.nio.file.Files;

/**
 * Spring WebMVC app on embedded Tomcat.
 *
 * The SDK's ArgosSpringInterceptor is registered by WebConfig.  The SDK's
 * ArgosServletFilter runs in front of the DispatcherServlet so it can buffer
 * the body for inspection and block before the controller is reached.
 */
public final class Application {
    public static void main(String[] args) throws Exception {
        String apiKey = env("ARGOS_API_KEY", "argus_env_f52569707c0778c53a85203022e59a95");
        String baseUrl = env("ARGOS_BASE_URL", "https://api.argossecops.com");
        int port = Integer.parseInt(env("PORT", "18191"));

        ArgosConfig config = ArgosConfig.builder(apiKey)
                .baseUrl(baseUrl)
                .syncMode(true)
                .build();
        ArgosClient client = new ArgosClient(config);

        MiddlewareConfig middlewareConfig = new MiddlewareConfig();
        middlewareConfig.setMode("sync");

        Tomcat tomcat = new Tomcat();
        tomcat.setPort(port);
        tomcat.setBaseDir(Files.createTempDirectory("argos-spring-").toString());
        tomcat.getConnector();

        Context ctx = tomcat.addContext("", new File(".").getAbsolutePath());

        FilterDef filterDef = new FilterDef();
        filterDef.setFilterName("argos");
        filterDef.setFilter(new ArgosServletFilter(client, middlewareConfig));
        ctx.addFilterDef(filterDef);

        FilterMap filterMap = new FilterMap();
        filterMap.setFilterName("argos");
        filterMap.addURLPattern("/*");
        ctx.addFilterMap(filterMap);

        WebConfig.setClient(client);

        org.springframework.web.context.support.AnnotationConfigWebApplicationContext webContext =
                new org.springframework.web.context.support.AnnotationConfigWebApplicationContext();
        webContext.register(WebConfig.class);

        // Let Tomcat initialize the servlet context; refreshing here would
        // fail because no ServletContext exists yet.
        DispatcherServlet dispatcher = new DispatcherServlet(webContext);

        Wrapper wrapper = Tomcat.addServlet(ctx, "dispatcher", dispatcher);
        wrapper.setLoadOnStartup(1);
        ctx.addServletMappingDecoded("/", "dispatcher");

        tomcat.start();
        System.out.println("[spring] http://127.0.0.1:" + port);
        tomcat.getServer().await();
    }

    private static String env(String key, String fallback) {
        String value = System.getenv(key);
        return value == null || value.isBlank() ? fallback : value;
    }
}
