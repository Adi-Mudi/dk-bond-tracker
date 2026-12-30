pluginManagement {
    val flutterSdkPath =
        run {
            val properties = java.util.Properties()
            file("local.properties").inputStream().use { properties.load(it) }
            val flutterSdkPath = properties.getProperty("flutter.sdk")
            require(flutterSdkPath != null) { "flutter.sdk not set in local.properties" }
            flutterSdkPath
        }

    includeBuild("$flutterSdkPath/packages/flutter_tools/gradle")

    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }

    // Gradle opens the catalog only after this file, so the two versions are read from it here.
    val catalog = file("gradle/libs.versions.toml").readText()

    fun version(name: String) =
        requireNotNull(Regex("(?m)^$name = \"(\\d[\\w.-]*)\"$").find(catalog)) {
            "gradle/libs.versions.toml has no true version for $name; it needs a line like $name = \"1.2.3\""
        }.groupValues[1]
    listOf("java", "compileSdk", "targetSdk", "minSdk", "ndk").forEach { version(it) }

    plugins {
        id("com.android.application") version version("agp")
        id("org.jetbrains.kotlin.android") version version("kotlin")
    }
}

plugins {
    id("dev.flutter.flutter-plugin-loader") version "1.0.0"
    id("com.android.application") apply false
    id("org.jetbrains.kotlin.android") apply false
}

// config/scripts/build_android.sh sets this for its first try, so a normal build needs no internet
if (System.getenv("DKBT_GRADLE_OFFLINE") == "1") gradle.startParameter.isOffline = true

include(":app")
