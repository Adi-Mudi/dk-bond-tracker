package com.dkbondtracker.app

import android.app.admin.DevicePolicyManager
import android.content.Intent
import android.os.Build
import android.os.Bundle
import io.flutter.embedding.android.FlutterFragmentActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

/** A fragment activity, because Android's unlock window needs one. */
class MainActivity : FlutterFragmentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // SEC-12: no picture of the app in the recent-apps view. Android 12 and older have no such
        // switch; there only the lock page, drawn when the app is left, covers it (not proven on a device).
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) setRecentsScreenshotEnabled(false)
    }

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "dkbt/phone").setMethodCallHandler { call, result ->
            if (call.method == "setScreenLock") {
                startActivity(Intent(DevicePolicyManager.ACTION_SET_NEW_PASSWORD))
                result.success(null)
            } else {
                result.notImplemented()
            }
        }
    }
}
