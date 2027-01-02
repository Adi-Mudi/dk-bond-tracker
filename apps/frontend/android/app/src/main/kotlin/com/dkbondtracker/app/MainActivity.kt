package com.dkbondtracker.app

import android.app.ActivityManager
import android.app.ApplicationExitInfo
import android.app.admin.DevicePolicyManager
import android.content.ClipData
import android.content.Intent
import android.net.ConnectivityManager
import android.os.Build
import android.os.Bundle
import android.os.Process
import android.os.SystemClock
import android.provider.Settings
import android.system.Os
import androidx.core.content.FileProvider
import com.flet.serious_python_android.PythonActivity
import io.flutter.embedding.android.FlutterFragmentActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.embedding.engine.FlutterEngineCache
import io.flutter.embedding.engine.dart.DartExecutor
import io.flutter.plugin.common.MethodChannel
import java.io.File
import java.util.zip.ZipFile
import kotlin.concurrent.thread

/** A fragment activity, because Android's unlock window needs one. */
class MainActivity : FlutterFragmentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        keepOneEngine()
        super.onCreate(savedInstanceState)
        // SEC-12: no picture of the app in the list of open apps. Android 12 and older can only forbid every picture, so
        // the owner takes no screenshots there. The test app stays free: the tester takes pictures of its test bonds.
        val isTestApp = packageName.endsWith(".test")
        val secure = android.view.WindowManager.LayoutParams.FLAG_SECURE
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) setRecentsScreenshotEnabled(false)
        else if (!isTestApp) window.setFlags(secure, secure)
    }

    override fun getCachedEngineId() = ENGINE

    private fun keepOneEngine() {
        if (FlutterEngineCache.getInstance().contains(ENGINE)) return
        nameThisProcess()
        val engine = FlutterEngine(applicationContext)
        FlutterEngineCache.getInstance().put(ENGINE, engine)
        // The id decides if the app has a lock. Another app cannot send this word: an engine that is kept reads none from outside.
        engine.dartExecutor.executeDartEntrypoint(DartExecutor.DartEntrypoint.createDefault(), listOf(packageName))
    }

    /**
     * serious_python and the start of Python write these names while Flutter already draws. A new name moves the list
     * of the process, and a thread that reads it then crashes the app. A name that is there moves nothing. The names
     * without a value get theirs when Python starts.
     */
    private fun nameThisProcess() {
        val later = listOf(
            "PYTHONHOME", "PYTHONPATH", "DKBT_DATA_DIR", "DKBT_BUILD", "DKBT_SECRETS_PORT",
        ).associateWith { "" }
        val now = mapOf(
            "ANDROID_NATIVE_LIBRARY_DIR" to applicationInfo.nativeLibraryDir,
            "ANDROID_APK_NATIVE_PREFIX" to nativePrefix(),
            "MAIN_ACTIVITY_HOST_CLASS_NAME" to PythonActivity::class.java.canonicalName,
            "MAIN_ACTIVITY_CLASS_NAME" to javaClass.canonicalName,
            "PYTHONDONTWRITEBYTECODE" to "1",
            "PYTHONNOUSERSITE" to "1",
            "PYTHONUNBUFFERED" to "1",
            "LC_CTYPE" to "UTF-8",
            "DKBT_BOOT_COUNT" to Settings.Global.getInt(contentResolver, Settings.Global.BOOT_COUNT, -1).toString(),
        )
        (now + later).forEach { (name, value) -> value?.let { Os.setenv(name, it, true) } }
    }

    /** Where Android finds the engine's own code: inside the installed file that holds it. */
    private fun nativePrefix(): String {
        val folder = "lib/${Build.SUPPORTED_ABIS.first()}/"
        val files = listOf(applicationInfo.sourceDir) + applicationInfo.splitSourceDirs.orEmpty()
        val holder = files.firstOrNull { file ->
            runCatching { ZipFile(file).use { it.getEntry(folder + "libdart_bridge.so") != null } }.getOrDefault(false)
        }
        return "${holder ?: applicationInfo.sourceDir}!/$folder"
    }

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "dkbt/phone").setMethodCallHandler { call, result ->
            when (call.method) {
                "setScreenLock" -> {
                    startActivity(Intent(DevicePolicyManager.ACTION_SET_NEW_PASSWORD))
                    result.success(null)
                }
                "identity" -> thread {
                    val made = runCatching { EngineIdentity.write(File(call.argument<String>("folder")!!)) }
                    runOnUiThread {
                        made.onSuccess { result.success(it) }.onFailure { result.error("identity", null, null) }
                    }
                }
                "connected" -> result.success(connected())
                "start" -> result.success(startFacts())
                "share" -> runCatching { share(call.argument("picture")!!, call.argument("text")!!) }
                    .onSuccess { result.success(null) }
                    .onFailure { result.error("share", null, null) }
                else -> result.notImplemented()
            }
        }
    }

    private fun connected() = getSystemService(ConnectivityManager::class.java).activeNetwork != null

    /** One watched bond as a picture and a text (FEAT-245). The owner picks the app that gets them. */
    private fun share(picture: ByteArray, text: String) {
        // One file, written anew each time.
        val file = File(File(cacheDir, "share").apply { mkdirs() }, "bond.png").apply { writeBytes(picture) }
        val address = FileProvider.getUriForFile(this, "$packageName.share", file)
        val send = Intent(Intent.ACTION_SEND).setType("image/png")
            .putExtra(Intent.EXTRA_STREAM, address)
            .putExtra(Intent.EXTRA_TEXT, text)
            .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        send.clipData = ClipData.newRawUri(null, address)
        startActivity(Intent.createChooser(send, null))
    }

    /** Facts for the app's own log (HO-OBS-04). Nothing here leaves the phone. */
    private fun startFacts(): Map<String, Any?> {
        val cold = !seen
        seen = true
        val app = packageManager.getPackageInfo(packageName, 0)
        return mapOf(
            "startKind" to if (cold) "cold" else "warm",
            // A warm start has no new process, so its time is not known.
            "timeToFirstScreenMs" to if (cold) SystemClock.elapsedRealtime() - Process.getStartElapsedRealtime() else null,
            "appVersion" to app.versionName,
            "buildNumber" to app.longVersionCode,
            "androidSdk" to Build.VERSION.SDK_INT,
            "deviceModel" to Build.MODEL,
            "exit" to if (cold) lastExit() else null,
        )
    }

    /** How the last run ended. Android 10 and older cannot tell. */
    private fun lastExit(): Map<String, Any?>? {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.R) return null
        val exit = getSystemService(ActivityManager::class.java)
            .getHistoricalProcessExitReasons(packageName, 0, 1).firstOrNull() ?: return null
        // Only the trace of a hanging app is text.
        val trace = if (exit.reason != ApplicationExitInfo.REASON_ANR) null else runCatching {
            exit.traceInputStream?.bufferedReader()?.use { r -> CharArray(8000).let { String(it, 0, maxOf(r.read(it), 0)) } }
        }.getOrNull()
        val reason = when (exit.reason) {
            ApplicationExitInfo.REASON_CRASH -> "crash"
            ApplicationExitInfo.REASON_CRASH_NATIVE -> "crash_native"
            ApplicationExitInfo.REASON_ANR -> "anr"
            ApplicationExitInfo.REASON_LOW_MEMORY -> "low_memory"
            ApplicationExitInfo.REASON_USER_REQUESTED, ApplicationExitInfo.REASON_USER_STOPPED -> "user_stop"
            ApplicationExitInfo.REASON_EXIT_SELF -> "exit_self"
            ApplicationExitInfo.REASON_SIGNALED -> "signaled"
            else -> "other_${exit.reason}"
        }
        return mapOf("reason" to reason, "time" to exit.timestamp, "description" to exit.description, "trace" to trace)
    }

    private companion object {
        /** True after the first start in this process. */
        var seen = false

        const val ENGINE = "app"
    }
}

/** Gives the picked app the one picture it may read. */
class ShareFiles : FileProvider()
