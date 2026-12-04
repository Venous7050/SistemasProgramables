package com.electronicloans.electronicloansapp.presentation.faceid

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Matrix
import android.net.Uri
import androidx.exifinterface.media.ExifInterface
import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import kotlin.math.max
import kotlin.math.roundToInt

/**
 * Normaliza imágenes capturadas por cámara o seleccionadas desde galería para el registro facial:
 * corrige orientación EXIF/rotación y reduce resolución a un máximo seguro antes de enviar al API.
 */
object FaceImageProcessor {

    private const val MAX_DIMENSION_PX = 1024
    private const val JPEG_QUALITY = 90

    fun processCapturedJpeg(bytes: ByteArray, rotationDegrees: Int): ByteArray {
        require(bytes.isNotEmpty()) { "La fotografía capturada está vacía." }
        val exifMatrix = runCatching {
            ExifInterface(ByteArrayInputStream(bytes)).toTransformMatrix()
        }.getOrNull()

        val bitmap = decodeDownsampled(bytes)
            ?: throw IllegalArgumentException("No se pudo procesar la fotografía capturada.")

        val matrix = exifMatrix?.takeIf { !it.isIdentity } ?: Matrix().apply {
            if (rotationDegrees != 0) postRotate(rotationDegrees.toFloat())
        }
        return normalizeAndCompress(bitmap, matrix)
    }

    fun processGalleryUri(context: Context, uri: Uri): ByteArray {
        val rawBytes = context.contentResolver.openInputStream(uri)?.use { it.readBytes() }
            ?: throw IllegalArgumentException("No se pudo leer la imagen seleccionada.")
        require(rawBytes.isNotEmpty()) { "La imagen seleccionada está vacía." }

        val matrix = runCatching {
            ExifInterface(ByteArrayInputStream(rawBytes)).toTransformMatrix()
        }.getOrDefault(Matrix())

        val bitmap = decodeDownsampled(rawBytes)
            ?: throw IllegalArgumentException("El archivo seleccionado no es una imagen válida.")

        return normalizeAndCompress(bitmap, matrix)
    }

    fun decodePreviewBitmap(bytes: ByteArray): Bitmap? =
        BitmapFactory.decodeByteArray(bytes, 0, bytes.size)

    private fun decodeDownsampled(bytes: ByteArray): Bitmap? {
        val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        BitmapFactory.decodeByteArray(bytes, 0, bytes.size, bounds)
        if (bounds.outWidth <= 0 || bounds.outHeight <= 0) return null

        var sampleSize = 1
        var longest = max(bounds.outWidth, bounds.outHeight)
        while (longest / sampleSize > MAX_DIMENSION_PX * 2) {
            sampleSize *= 2
        }

        val options = BitmapFactory.Options().apply { inSampleSize = sampleSize }
        return BitmapFactory.decodeByteArray(bytes, 0, bytes.size, options)
    }

    private fun normalizeAndCompress(source: Bitmap, transform: Matrix): ByteArray {
        val transformed = if (transform.isIdentity) {
            source
        } else {
            Bitmap.createBitmap(source, 0, 0, source.width, source.height, transform, true).also {
                if (it !== source) source.recycle()
            }
        }

        val longest = max(transformed.width, transformed.height)
        val finalBitmap = if (longest > MAX_DIMENSION_PX) {
            val scale = MAX_DIMENSION_PX.toFloat() / longest.toFloat()
            val targetW = (transformed.width * scale).roundToInt().coerceAtLeast(1)
            val targetH = (transformed.height * scale).roundToInt().coerceAtLeast(1)
            Bitmap.createScaledBitmap(transformed, targetW, targetH, true).also {
                if (it !== transformed) transformed.recycle()
            }
        } else {
            transformed
        }

        return ByteArrayOutputStream().use { out ->
            check(finalBitmap.compress(Bitmap.CompressFormat.JPEG, JPEG_QUALITY, out)) {
                "No se pudo comprimir la imagen facial."
            }
            finalBitmap.recycle()
            out.toByteArray()
        }
    }

    private fun ExifInterface.toTransformMatrix(): Matrix {
        val orientation = getAttributeInt(
            ExifInterface.TAG_ORIENTATION,
            ExifInterface.ORIENTATION_NORMAL
        )
        return Matrix().apply {
            when (orientation) {
                ExifInterface.ORIENTATION_FLIP_HORIZONTAL -> postScale(-1f, 1f)
                ExifInterface.ORIENTATION_ROTATE_180 -> postRotate(180f)
                ExifInterface.ORIENTATION_FLIP_VERTICAL -> {
                    postRotate(180f)
                    postScale(-1f, 1f)
                }
                ExifInterface.ORIENTATION_TRANSPOSE -> {
                    postRotate(90f)
                    postScale(-1f, 1f)
                }
                ExifInterface.ORIENTATION_ROTATE_90 -> postRotate(90f)
                ExifInterface.ORIENTATION_TRANSVERSE -> {
                    postRotate(270f)
                    postScale(-1f, 1f)
                }
                ExifInterface.ORIENTATION_ROTATE_270 -> postRotate(270f)
            }
        }
    }
}
