plugins {
    java
    application
}

group = "com.argos.test"
version = "0.1.0"

repositories {
    mavenCentral()
}

java {
    toolchain {
        languageVersion.set(JavaLanguageVersion.of(17))
    }
}

dependencies {
    implementation("org.springframework:spring-webmvc:6.1.14")
    implementation("org.springframework:spring-context:6.1.14")
    implementation("com.fasterxml.jackson.core:jackson-databind:2.17.2")
    implementation("org.apache.tomcat.embed:tomcat-embed-core:10.1.34")
    implementation("jakarta.servlet:jakarta.servlet-api:6.0.0")

    implementation("com.argossecops:argos-java:1.1.0")
}

application {
    mainClass.set("com.argos.test.spring.Application")
}

tasks.named<JavaExec>("run") {
    standardInput = System.`in`
}
