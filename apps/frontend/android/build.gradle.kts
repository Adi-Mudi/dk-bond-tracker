plugins {
    alias(libs.plugins.android.application) apply false
    alias(libs.plugins.kotlin.android) apply false
}

allprojects {
    repositories {
        google()
        mavenCentral()
    }
    // Flutter's own files are only on Flutter's server. Without this rule every build asks Google and Maven Central for
    // them first, and a "too many requests" there stops the build. It holds for the sources that plugins add too.
    repositories.withType<MavenArtifactRepository>().configureEach {
        if (!"$url".startsWith("https://storage.googleapis.com/download.flutter.io")) {
            content { excludeGroup("io.flutter") }
        }
    }
}

val newBuildDir: Directory =
    rootProject.layout.buildDirectory
        .dir("../../build")
        .get()
rootProject.layout.buildDirectory.value(newBuildDir)

subprojects {
    val newSubprojectBuildDir: Directory = newBuildDir.dir(project.name)
    project.layout.buildDirectory.value(newSubprojectBuildDir)
}
subprojects {
    project.evaluationDependsOn(":app")
}

tasks.register<Delete>("clean") {
    delete(rootProject.layout.buildDirectory)
}
