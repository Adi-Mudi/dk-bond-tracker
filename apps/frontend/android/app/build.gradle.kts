plugins {
    id("com.android.application")
    // The Flutter Gradle Plugin must be applied after the Android and Kotlin Gradle plugins.
    id("dev.flutter.flutter-gradle-plugin")
}

android {
    namespace = "com.dkbondtracker.app"
    compileSdk = libs.versions.compileSdk.get().toInt()
    ndkVersion = libs.versions.ndk.get()

    compileOptions {
        sourceCompatibility = JavaVersion.toVersion(libs.versions.java.get())
        targetCompatibility = JavaVersion.toVersion(libs.versions.java.get())
    }

    defaultConfig {
        // TODO: Specify your own unique Application ID (https://developer.android.com/studio/build/application-id.html).
        applicationId = "com.dkbondtracker.app"
        // You can update the following values to match your application needs.
        // For more information, see: https://flutter.dev/to/review-gradle-config.
        minSdk = libs.versions.minSdk.get().toInt()
        targetSdk = libs.versions.targetSdk.get().toInt()
        // Uses the version code from pubspec.yaml. When using split APKs, 1000 * ABI_VERSION
        // is added automatically by Flutter. (https://developer.android.com/studio/build/configure-apk-splits#configure-APK-versions)
        // You can force using the value of versionCode by specifying the `-P force-version-code-ignoring-abi=true`
        // flag during build.
        versionCode = flutter.versionCode
        versionName = flutter.versionName
    }

    buildTypes {
        release {
            // TODO: Add your own signing config for the release build.
            // Signing with the debug keys for now, so `flutter run --release` works.
            signingConfig = signingConfigs.getByName("debug")
        }
    }

    // Three apps of one code (ADR-0074). The id alone decides about lock and ribbon (lib/core/storage/phone_lock.dart);
    // the launcher icon of "trial" and "dev" has a mark (src/trial, src/dev). Gradle refuses a name that begins with "test".
    flavorDimensions += "app"
    productFlavors {
        create("real") {
            dimension = "app"
            manifestPlaceholders["appLabel"] = "DK Bond Alert"
        }
        create("trial") {
            dimension = "app"
            applicationIdSuffix = ".test"
            versionNameSuffix = "-test"
            manifestPlaceholders["appLabel"] = "TEST Bond Alert"
        }
        create("dev") {
            dimension = "app"
            applicationIdSuffix = ".dev"
            versionNameSuffix = "-dev"
            manifestPlaceholders["appLabel"] = "DEV Bond Alert"
        }
    }
}

kotlin {
    compilerOptions {
        jvmTarget = org.jetbrains.kotlin.gradle.dsl.JvmTarget.fromTarget(libs.versions.java.get())
    }
}

flutter {
    source = "../.."
}

// The packages of the real app and of the TEST app are locked in gradle.lockfile; the build stops when one has another version.
// New lock after a wanted change: WRITE_LOCKS=1 config/scripts/build_android.sh release
configurations.matching { it.name == "realReleaseRuntimeClasspath" || it.name == "trialReleaseRuntimeClasspath" }.configureEach {
    resolutionStrategy.activateDependencyLocking()
}
