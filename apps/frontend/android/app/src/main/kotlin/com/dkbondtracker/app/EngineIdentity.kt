package com.dkbondtracker.app

import android.system.Os
import android.system.OsConstants
import android.util.Base64
import java.io.File
import java.io.FileOutputStream
import java.math.BigInteger
import java.security.KeyPair
import java.security.KeyPairGenerator
import java.security.SecureRandom
import java.security.Signature
import java.security.spec.ECGenParameterSpec

/**
 * A new key and a certificate for 127.0.0.1, for one start of the engine (ADR-0068). Android makes the key and the
 * signature; only the form around them (X.509, RFC 5280) is written here. The engine reads the file once and deletes it.
 * It may wait for the file already, so the file appears complete or not at all: written beside, then renamed.
 */
object EngineIdentity {
    /** Writes both to run/identity in [folder], and returns the certificate alone: the key never leaves the file. */
    fun write(folder: File): String {
        val pair = KeyPairGenerator.getInstance("EC").apply { initialize(ECGenParameterSpec("secp256r1")) }.generateKeyPair()
        val certificate = pem("CERTIFICATE", certificate(pair))
        val file = File(folder, "run/identity").apply { parentFile!!.mkdirs(); delete() }
        val beside = File(folder, "run/identity.new").apply { delete() }
        val onlyTheApp = OsConstants.S_IRUSR or OsConstants.S_IWUSR
        val door = Os.open(beside.path, OsConstants.O_WRONLY or OsConstants.O_CREAT or OsConstants.O_EXCL, onlyTheApp)
        try {
            FileOutputStream(door).use { it.write((pem("PRIVATE KEY", pair.private.encoded) + certificate).toByteArray()) }
            Os.rename(beside.path, file.path)
        } finally {
            beside.delete()   // only there after a fault, for example on a full phone
        }
        return certificate
    }

    private fun certificate(pair: KeyPair): ByteArray {
        val name = der(SEQUENCE, der(SET, der(SEQUENCE, der(OID, COMMON_NAME), der(UTF8, "engine".toByteArray()))))
        // The time is wide on purpose: the clock of a phone can be wrong, and the key is gone with the engine.
        val time = der(SEQUENCE, der(TIME, "700101000000Z".toByteArray()), der(TIME, "491231235959Z".toByteArray()))
        val number = BigInteger(126, SecureRandom()).add(BigInteger.ONE).toByteArray()
        val content = der(
            SEQUENCE,
            der(VERSION, der(INTEGER, byteArrayOf(2))),
            der(INTEGER, number),
            der(SEQUENCE, der(OID, ECDSA_SHA256)),
            name,
            time,
            name,
            pair.public.encoded,
            der(EXTENSIONS, der(SEQUENCE, extension(ADDRESS, der(SEQUENCE, der(IP, byteArrayOf(127, 0, 0, 1)))),
                extension(CONSTRAINTS, der(SEQUENCE)), extension(KEY_USAGE, byteArrayOf(3, 2, 7, 0x80.toByte())))),
        )
        val signed = Signature.getInstance("SHA256withECDSA").run { initSign(pair.private); update(content); sign() }
        return der(SEQUENCE, content, der(SEQUENCE, der(OID, ECDSA_SHA256)), der(BITS, byteArrayOf(0), signed))
    }

    private fun extension(id: ByteArray, value: ByteArray) =
        der(SEQUENCE, der(OID, id), der(BOOLEAN, byteArrayOf(-1)), der(OCTETS, value))

    /** Tag, length and content (X.690, DER). */
    private fun der(tag: Int, vararg parts: ByteArray): ByteArray {
        val body = parts.fold(ByteArray(0)) { all, one -> all + one }
        val size = BigInteger.valueOf(body.size.toLong()).toByteArray().dropWhile { it == 0.toByte() }.toByteArray()
        val length = if (body.size < 128) byteArrayOf(body.size.toByte()) else byteArrayOf((0x80 + size.size).toByte()) + size
        return byteArrayOf(tag.toByte()) + length + body
    }

    private fun pem(name: String, bytes: ByteArray) =
        "-----BEGIN $name-----\n${Base64.encodeToString(bytes, Base64.DEFAULT)}-----END $name-----\n"

    private const val BOOLEAN = 0x01
    private const val INTEGER = 0x02
    private const val BITS = 0x03
    private const val OCTETS = 0x04
    private const val OID = 0x06
    private const val UTF8 = 0x0C
    private const val TIME = 0x17
    private const val SEQUENCE = 0x30
    private const val SET = 0x31
    private const val IP = 0x87
    private const val VERSION = 0xA0
    private const val EXTENSIONS = 0xA3
    private val COMMON_NAME = byteArrayOf(0x55, 0x04, 0x03)
    private val ADDRESS = byteArrayOf(0x55, 0x1D, 0x11)
    private val CONSTRAINTS = byteArrayOf(0x55, 0x1D, 0x13)
    private val KEY_USAGE = byteArrayOf(0x55, 0x1D, 0x0F)
    private val ECDSA_SHA256 = byteArrayOf(0x2A, 0x86.toByte(), 0x48, 0xCE.toByte(), 0x3D, 0x04, 0x03, 0x02)
}
