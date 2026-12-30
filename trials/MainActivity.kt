package com.example.trial

import android.content.Context
import android.hardware.biometrics.BiometricManager.Authenticators.BIOMETRIC_STRONG
import android.hardware.biometrics.BiometricManager.Authenticators.DEVICE_CREDENTIAL
import android.hardware.biometrics.BiometricPrompt
import android.os.CancellationSignal
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import io.flutter.embedding.android.FlutterFragmentActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

/** The options that are built by hand: they are in every version of the trial, so the sizes can be compared. */
class MainActivity : FlutterFragmentActivity() {
    private val box by lazy { getSharedPreferences("trial", Context.MODE_PRIVATE) }

    private fun key(): SecretKey {
        val store = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        (store.getKey("trial", null) as SecretKey?)?.let { return it }
        val rules = KeyGenParameterSpec.Builder("trial", KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
            .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            .build()
        return KeyGenerator.getInstance("AES", "AndroidKeyStore").apply { init(rules) }.generateKey()
    }

    private fun put(name: String, value: String) {
        val cipher = Cipher.getInstance("AES/GCM/NoPadding").apply { init(Cipher.ENCRYPT_MODE, key()) }
        val all = cipher.iv + cipher.doFinal(value.toByteArray())
        box.edit().putString(name, Base64.encodeToString(all, Base64.NO_WRAP)).commit()
    }

    private fun get(name: String): String? {
        val all = Base64.decode(box.getString(name, null) ?: return null, Base64.NO_WRAP)
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.DECRYPT_MODE, key(), GCMParameterSpec(128, all, 0, 12))
        return String(cipher.doFinal(all, 12, all.size - 12))
    }

    private fun unlock(reason: String, result: MethodChannel.Result) {
        BiometricPrompt.Builder(this).setTitle(reason)
            .setAllowedAuthenticators(BIOMETRIC_STRONG or DEVICE_CREDENTIAL).build()
            .authenticate(CancellationSignal(), mainExecutor, object : BiometricPrompt.AuthenticationCallback() {
                override fun onAuthenticationSucceeded(found: BiometricPrompt.AuthenticationResult) = result.success(true)
                override fun onAuthenticationError(code: Int, text: CharSequence) = result.success(false)
            })
    }

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "trial").setMethodCallHandler { call, result ->
            val given = call.arguments as List<*>?
            when (call.method) {
                "put" -> { put(given!![0] as String, given[1] as String); result.success(null) }
                "get" -> result.success(get(given!![0] as String))
                "delete" -> { box.edit().remove(given!![0] as String).commit(); result.success(null) }
                "folder" -> result.success(filesDir.path)
                "unlock" -> unlock(given!![0] as String, result)
                else -> result.notImplemented()
            }
        }
    }
}
