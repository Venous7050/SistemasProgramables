package com.electronicloans.electronicloansapp.presentation.faceid

import android.Manifest
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.provider.Settings
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageCapture
import androidx.camera.core.ImageCaptureException
import androidx.camera.core.ImageProxy
import androidx.camera.core.Preview
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.view.PreviewView
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.content.ContextCompat
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.electronicloans.electronicloansapp.presentation.common.SpeAlertError
import com.electronicloans.electronicloansapp.presentation.common.SpeConfirmDialog
import com.electronicloans.electronicloansapp.presentation.common.SpeIcons
import com.electronicloans.electronicloansapp.ui.theme.SpeTheme
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

@Composable
fun FaceIdScreen(
    state: FaceIdUiState,
    studentFullName: String,
    studentEmail: String,
    onStartCapture: () -> Unit,
    onCancelCapture: () -> Unit,
    onPhotoCaptured: (ByteArray) -> Unit,
    onRetakePhoto: () -> Unit,
    onCaptureError: (String) -> Unit,
    onRegisterFace: () -> Unit,
    onRequestDelete: () -> Unit,
    onConfirmDelete: () -> Unit,
    onDismissDelete: () -> Unit,
    onDismissError: () -> Unit,
    onDismissSuccess: () -> Unit
) {
    val spe = SpeTheme.colors
    val context = LocalContext.current
    val lifecycleOwner = LocalLifecycleOwner.current
    val scope = rememberCoroutineScope()

    var hasCameraPermission by remember(context) {
        mutableStateOf(hasPermission(context, Manifest.permission.CAMERA))
    }
    var permissionRequestedOnce by remember { mutableStateOf(false) }
    var isProcessingPhoto by remember { mutableStateOf(false) }

    DisposableEffect(lifecycleOwner, context) {
        val observer = LifecycleEventObserver { _, event ->
            if (event == Lifecycle.Event.ON_RESUME) {
                hasCameraPermission = hasPermission(context, Manifest.permission.CAMERA)
            }
        }
        lifecycleOwner.lifecycle.addObserver(observer)
        onDispose { lifecycleOwner.lifecycle.removeObserver(observer) }
    }

    val permissionLauncher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.RequestPermission()
    ) { granted ->
        permissionRequestedOnce = true
        hasCameraPermission = granted
    }

    val galleryLauncher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.PickVisualMedia()
    ) { uri: Uri? ->
        if (uri == null) return@rememberLauncherForActivityResult
        scope.launch {
            isProcessingPhoto = true
            try {
                val processed = withContext(Dispatchers.IO) {
                    FaceImageProcessor.processGalleryUri(context, uri)
                }
                onPhotoCaptured(processed)
            } catch (e: Throwable) {
                onCaptureError(e.message ?: "No se pudo procesar la imagen seleccionada.")
            } finally {
                isProcessingPhoto = false
            }
        }
    }

    if (state.showDeleteConfirm) {
        SpeConfirmDialog(
            title = "Eliminar registro facial",
            message = "¿Deseas eliminar tu rostro registrado? Tendrás que volver a registrarlo para iniciar sesión con FaceID.",
            confirmLabel = "Eliminar",
            isDestructive = true,
            onConfirm = onConfirmDelete,
            onDismiss = onDismissDelete
        )
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        state.errorMessage?.let { msg ->
            SpeAlertError(message = msg, onDismiss = onDismissError)
        }

        state.successMessage?.let { msg ->
            Surface(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(12.dp),
                color = spe.successContainer,
                border = BorderStroke(1.dp, spe.onSuccessContainer.copy(alpha = 0.35f))
            ) {
                Row(
                    modifier = Modifier.padding(horizontal = 14.dp, vertical = 12.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    Text(
                        text = msg,
                        color = spe.onSuccessContainer,
                        style = MaterialTheme.typography.bodyMedium,
                        modifier = Modifier.weight(1f)
                    )
                    IconButton(onClick = onDismissSuccess, modifier = Modifier.size(28.dp)) {
                        Icon(
                            imageVector = SpeIcons.Close,
                            contentDescription = "Cerrar mensaje",
                            tint = spe.onSuccessContainer,
                            modifier = Modifier.size(16.dp)
                        )
                    }
                }
            }
        }

        // Tarjeta de encabezado y estado actual de FaceID
        FaceIdStatusHeaderCard(
            state = state,
            studentFullName = studentFullName,
            studentEmail = studentEmail
        )

        if (state.isCheckingStatus) {
            Surface(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(16.dp),
                color = spe.card,
                border = BorderStroke(1.dp, spe.divider)
            ) {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(20.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    CircularProgressIndicator(modifier = Modifier.size(22.dp), strokeWidth = 2.5.dp)
                    Text(
                        text = "Verificando estado de FaceID...",
                        style = MaterialTheme.typography.bodyMedium,
                        color = spe.mutedText
                    )
                }
            }
        } else if (state.isRegistered == true && !state.isCaptureMode && state.capturedPhoto == null) {
            FaceIdRegisteredActionsCard(
                isBusy = state.isDeleting || state.isUploading,
                onUpdateFace = onStartCapture,
                onDeleteFace = onRequestDelete
            )
        } else {
            FaceIdCaptureCard(
                state = state,
                hasCameraPermission = hasCameraPermission,
                permissionRequestedOnce = permissionRequestedOnce,
                isProcessingPhoto = isProcessingPhoto,
                onRequestCameraPermission = { permissionLauncher.launch(Manifest.permission.CAMERA) },
                onOpenAppSettings = {
                    val intent = Intent(
                        Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                        Uri.fromParts("package", context.packageName, null)
                    )
                    context.startActivity(intent)
                },
                onPickFromGallery = {
                    galleryLauncher.launch(
                        PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly)
                    )
                },
                onPhotoCaptured = { rawBytes, rotation ->
                    scope.launch {
                        isProcessingPhoto = true
                        try {
                            val processed = withContext(Dispatchers.Default) {
                                FaceImageProcessor.processCapturedJpeg(rawBytes, rotation)
                            }
                            onPhotoCaptured(processed)
                        } catch (e: Throwable) {
                            onCaptureError(e.message ?: "No se pudo procesar la fotografía.")
                        } finally {
                            isProcessingPhoto = false
                        }
                    }
                },
                onCaptureError = onCaptureError,
                onRetakePhoto = onRetakePhoto,
                onRegisterFace = onRegisterFace,
                onCancelCapture = onCancelCapture
            )
        }
    }
}

@Composable
private fun FaceIdStatusHeaderCard(
    state: FaceIdUiState,
    studentFullName: String,
    studentEmail: String
) {
    val spe = SpeTheme.colors
    Surface(
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(16.dp),
        color = spe.base300,
        shadowElevation = 2.dp
    ) {
        Column(
            modifier = Modifier.padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            Row(
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Icon(
                    imageVector = SpeIcons.FaceId,
                    contentDescription = null,
                    tint = MaterialTheme.colorScheme.primary,
                    modifier = Modifier.size(26.dp)
                )
                Column(modifier = Modifier.weight(1f)) {
                    Text(
                        text = "Registro facial (FaceID)",
                        style = MaterialTheme.typography.titleLarge
                    )
                    Text(
                        text = studentFullName.ifBlank { studentEmail }.ifBlank { "Cuenta de estudiante" },
                        style = MaterialTheme.typography.bodyMedium,
                        color = spe.mutedText
                    )
                }
            }

            val badgeBg = when (state.isRegistered) {
                true -> spe.successContainer
                false -> spe.warningContainer
                null -> spe.base200
            }
            val badgeFg = when (state.isRegistered) {
                true -> spe.onSuccessContainer
                false -> spe.onWarningContainer
                null -> spe.mutedText
            }
            val badgeLabel = when {
                state.isCheckingStatus -> "Consultando estado..."
                state.isRegistered == true -> "Rostro registrado para FaceID"
                state.isRegistered == false -> "Sin rostro registrado"
                else -> "Listo para registrar rostro"
            }

            Surface(
                shape = RoundedCornerShape(999.dp),
                color = badgeBg
            ) {
                Text(
                    text = badgeLabel,
                    style = MaterialTheme.typography.labelSmall,
                    fontWeight = FontWeight.SemiBold,
                    color = badgeFg,
                    modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp)
                )
            }
        }
    }
}

@Composable
private fun FaceIdRegisteredActionsCard(
    isBusy: Boolean,
    onUpdateFace: () -> Unit,
    onDeleteFace: () -> Unit
) {
    val spe = SpeTheme.colors
    Surface(
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(16.dp),
        color = spe.card,
        border = BorderStroke(1.dp, spe.divider),
        shadowElevation = 2.dp
    ) {
        Column(
            modifier = Modifier.padding(18.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            Text(
                text = "Tu acceso con FaceID está activo",
                style = MaterialTheme.typography.titleMedium
            )
            Text(
                text = "Puedes acercarte a la estación con cámara para iniciar sesión usando reconocimiento facial. Si cambiaste tu apariencia o deseas mejorar el reconocimiento, actualiza tu fotografía.",
                style = MaterialTheme.typography.bodyMedium,
                color = spe.mutedText
            )

            Button(
                onClick = onUpdateFace,
                enabled = !isBusy,
                shape = RoundedCornerShape(10.dp),
                modifier = Modifier
                    .fillMaxWidth()
                    .height(48.dp)
            ) {
                Icon(
                    imageVector = SpeIcons.Camera,
                    contentDescription = null,
                    modifier = Modifier.size(18.dp)
                )
                Spacer(Modifier.width(8.dp))
                Text("Actualizar rostro")
            }

            OutlinedButton(
                onClick = onDeleteFace,
                enabled = !isBusy,
                shape = RoundedCornerShape(10.dp),
                colors = ButtonDefaults.outlinedButtonColors(
                    contentColor = MaterialTheme.colorScheme.error
                ),
                modifier = Modifier
                    .fillMaxWidth()
                    .height(46.dp)
            ) {
                if (isBusy) {
                    CircularProgressIndicator(modifier = Modifier.size(18.dp), strokeWidth = 2.dp)
                    Spacer(Modifier.width(8.dp))
                    Text("Eliminando...")
                } else {
                    Icon(
                        imageVector = SpeIcons.Trash,
                        contentDescription = null,
                        modifier = Modifier.size(18.dp)
                    )
                    Spacer(Modifier.width(8.dp))
                    Text("Eliminar registro facial")
                }
            }
        }
    }
}

@Composable
private fun FaceIdCaptureCard(
    state: FaceIdUiState,
    hasCameraPermission: Boolean,
    permissionRequestedOnce: Boolean,
    isProcessingPhoto: Boolean,
    onRequestCameraPermission: () -> Unit,
    onOpenAppSettings: () -> Unit,
    onPickFromGallery: () -> Unit,
    onPhotoCaptured: (ByteArray, Int) -> Unit,
    onCaptureError: (String) -> Unit,
    onRetakePhoto: () -> Unit,
    onRegisterFace: () -> Unit,
    onCancelCapture: () -> Unit
) {
    val spe = SpeTheme.colors
    val busy = state.isUploading || state.isDeleting || isProcessingPhoto

    Surface(
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(16.dp),
        color = spe.card,
        border = BorderStroke(1.dp, spe.divider),
        shadowElevation = 2.dp
    ) {
        Column(
            modifier = Modifier.padding(18.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            Text(
                text = if (state.isRegistered == true) "Actualizar rostro para FaceID" else "Registra tu rostro",
                style = MaterialTheme.typography.titleMedium
            )
            Text(
                text = "Toma una foto frontal con buena iluminación, sin gorra, cubrebocas ni lentes oscuros.",
                style = MaterialTheme.typography.bodyMedium,
                color = spe.mutedText
            )

            val captured = state.capturedPhoto
            if (captured != null) {
                val bitmap = remember(captured) {
                    FaceImageProcessor.decodePreviewBitmap(captured.bytes)?.asImageBitmap()
                }
                Box(
                    modifier = Modifier
                        .fillMaxWidth()
                        .aspectRatio(3f / 4f)
                        .clip(RoundedCornerShape(14.dp))
                        .background(spe.base200),
                    contentAlignment = Alignment.Center
                ) {
                    if (bitmap != null) {
                        Image(
                            bitmap = bitmap,
                            contentDescription = "Vista previa del rostro capturado",
                            contentScale = ContentScale.Crop,
                            modifier = Modifier.fillMaxSize()
                        )
                    } else {
                        Text("No se pudo mostrar la vista previa", color = spe.mutedText)
                    }
                }

                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    OutlinedButton(
                        onClick = onRetakePhoto,
                        enabled = !busy,
                        shape = RoundedCornerShape(10.dp),
                        modifier = Modifier
                            .weight(1f)
                            .height(48.dp)
                    ) {
                        Text("Tomar otra")
                    }
                    Button(
                        onClick = onRegisterFace,
                        enabled = !busy,
                        shape = RoundedCornerShape(10.dp),
                        modifier = Modifier
                            .weight(1f)
                            .height(48.dp)
                    ) {
                        if (state.isUploading) {
                            CircularProgressIndicator(
                                modifier = Modifier.size(18.dp),
                                strokeWidth = 2.dp,
                                color = MaterialTheme.colorScheme.onPrimary
                            )
                            Spacer(Modifier.width(8.dp))
                            Text("Registrando...")
                        } else {
                            Text("Guardar rostro")
                        }
                    }
                }
            } else if (hasCameraPermission) {
                CameraPreviewCaptureSection(
                    isBusy = busy,
                    onPhotoCaptured = onPhotoCaptured,
                    onCaptureError = onCaptureError,
                    onPickFromGallery = onPickFromGallery
                )
            } else {
                Surface(
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(12.dp),
                    color = spe.base200,
                    border = BorderStroke(1.dp, spe.divider)
                ) {
                    Column(
                        modifier = Modifier.padding(16.dp),
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.spacedBy(10.dp)
                    ) {
                        Icon(
                            imageVector = SpeIcons.Camera,
                            contentDescription = null,
                            tint = MaterialTheme.colorScheme.primary,
                            modifier = Modifier.size(34.dp)
                        )
                        Text(
                            text = "Permiso de cámara requerido",
                            style = MaterialTheme.typography.titleSmall,
                            fontWeight = FontWeight.SemiBold,
                            textAlign = TextAlign.Center
                        )
                        Text(
                            text = "Autoriza el acceso a la cámara para capturar tu rostro directamente o selecciona una fotografía de tu galería.",
                            style = MaterialTheme.typography.bodySmall,
                            color = spe.mutedText,
                            textAlign = TextAlign.Center
                        )
                        Button(
                            onClick = if (permissionRequestedOnce) onOpenAppSettings else onRequestCameraPermission,
                            enabled = !busy,
                            shape = RoundedCornerShape(10.dp),
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Text(if (permissionRequestedOnce) "Abrir ajustes de la app" else "Permitir cámara")
                        }
                        OutlinedButton(
                            onClick = onPickFromGallery,
                            enabled = !busy,
                            shape = RoundedCornerShape(10.dp),
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Text("Elegir foto de galería")
                        }
                    }
                }
            }

            if (state.isRegistered == true) {
                TextButton(
                    onClick = onCancelCapture,
                    enabled = !busy,
                    modifier = Modifier.align(Alignment.CenterHorizontally)
                ) {
                    Text("Cancelar actualización")
                }
            }
        }
    }
}

@Composable
private fun CameraPreviewCaptureSection(
    isBusy: Boolean,
    onPhotoCaptured: (ByteArray, Int) -> Unit,
    onCaptureError: (String) -> Unit,
    onPickFromGallery: () -> Unit
) {
    val spe = SpeTheme.colors
    val context = LocalContext.current
    val lifecycleOwner = LocalLifecycleOwner.current

    var useFrontCamera by remember { mutableStateOf(true) }
    var canSwitchCamera by remember { mutableStateOf(false) }
    var cameraAvailable by remember { mutableStateOf(true) }
    var imageCapture by remember { mutableStateOf<ImageCapture?>(null) }
    var isTakingPhoto by remember { mutableStateOf(false) }

    val previewView = remember(context) {
        PreviewView(context).apply {
            scaleType = PreviewView.ScaleType.FILL_CENTER
            implementationMode = PreviewView.ImplementationMode.COMPATIBLE
        }
    }

    DisposableEffect(lifecycleOwner, useFrontCamera) {
        val providerFuture = ProcessCameraProvider.getInstance(context)
        val executor = ContextCompat.getMainExecutor(context)
        var boundProvider: ProcessCameraProvider? = null

        val listener = Runnable {
            try {
                val provider = providerFuture.get()
                boundProvider = provider
                val hasFront = provider.hasCamera(CameraSelector.DEFAULT_FRONT_CAMERA)
                val hasBack = provider.hasCamera(CameraSelector.DEFAULT_BACK_CAMERA)
                canSwitchCamera = hasFront && hasBack

                val selector = when {
                    useFrontCamera && hasFront -> CameraSelector.DEFAULT_FRONT_CAMERA
                    !useFrontCamera && hasBack -> CameraSelector.DEFAULT_BACK_CAMERA
                    hasFront -> CameraSelector.DEFAULT_FRONT_CAMERA
                    hasBack -> CameraSelector.DEFAULT_BACK_CAMERA
                    else -> {
                        cameraAvailable = false
                        onCaptureError("No se encontró ninguna cámara disponible en el dispositivo.")
                        return@Runnable
                    }
                }
                cameraAvailable = true

                val preview = Preview.Builder().build().apply {
                    surfaceProvider = previewView.surfaceProvider
                }
                val capture = ImageCapture.Builder()
                    .setCaptureMode(ImageCapture.CAPTURE_MODE_MINIMIZE_LATENCY)
                    .build()

                provider.unbindAll()
                provider.bindToLifecycle(lifecycleOwner, selector, preview, capture)
                imageCapture = capture
            } catch (e: Exception) {
                cameraAvailable = false
                onCaptureError("No se pudo iniciar la cámara: ${e.message ?: "error desconocido"}")
            }
        }

        providerFuture.addListener(listener, executor)
        onDispose {
            runCatching { boundProvider?.unbindAll() }
            imageCapture = null
        }
    }

    if (cameraAvailable) {
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .aspectRatio(3f / 4f)
                .clip(RoundedCornerShape(14.dp))
                .background(Color.Black)
        ) {
            AndroidView(
                factory = { previewView },
                modifier = Modifier.fillMaxSize()
            )

            FaceGuideOverlay(
                guideColor = MaterialTheme.colorScheme.primary,
                modifier = Modifier.fillMaxSize()
            )

            if (canSwitchCamera) {
                FilledTonalIconButton(
                    onClick = { useFrontCamera = !useFrontCamera },
                    enabled = !isBusy && !isTakingPhoto,
                    modifier = Modifier
                        .align(Alignment.TopEnd)
                        .padding(10.dp)
                ) {
                    Icon(
                        imageVector = SpeIcons.SwitchCamera,
                        contentDescription = "Cambiar cámara",
                        modifier = Modifier.size(20.dp)
                    )
                }
            }

            Surface(
                shape = RoundedCornerShape(999.dp),
                color = Color.Black.copy(alpha = 0.55f),
                modifier = Modifier
                    .align(Alignment.BottomCenter)
                    .padding(bottom = 12.dp)
            ) {
                Text(
                    text = "Centra tu rostro dentro del óvalo",
                    style = MaterialTheme.typography.labelSmall,
                    color = Color.White,
                    modifier = Modifier.padding(horizontal = 12.dp, vertical = 6.dp)
                )
            }
        }

        Button(
            onClick = {
                val capture = imageCapture ?: return@Button
                if (isTakingPhoto || isBusy) return@Button
                isTakingPhoto = true
                capture.takePicture(
                    ContextCompat.getMainExecutor(context),
                    object : ImageCapture.OnImageCapturedCallback() {
                        override fun onCaptureSuccess(image: ImageProxy) {
                            val (bytes, rotation) = image.use { proxy ->
                                val rot = proxy.imageInfo.rotationDegrees
                                val buffer = proxy.planes.firstOrNull()?.buffer
                                val raw = if (buffer != null) {
                                    ByteArray(buffer.remaining()).also { buffer.get(it) }
                                } else {
                                    ByteArray(0)
                                }
                                raw to rot
                            }
                            isTakingPhoto = false
                            if (bytes.isEmpty()) {
                                onCaptureError("No se pudo obtener la imagen de la cámara.")
                            } else {
                                onPhotoCaptured(bytes, rotation)
                            }
                        }

                        override fun onError(exception: ImageCaptureException) {
                            isTakingPhoto = false
                            onCaptureError("Error al capturar foto: ${exception.message ?: "intenta de nuevo"}")
                        }
                    }
                )
            },
            enabled = !isBusy && !isTakingPhoto && imageCapture != null,
            shape = RoundedCornerShape(10.dp),
            modifier = Modifier
                .fillMaxWidth()
                .height(48.dp)
        ) {
            if (isTakingPhoto || isBusy) {
                CircularProgressIndicator(
                    modifier = Modifier.size(18.dp),
                    strokeWidth = 2.dp,
                    color = MaterialTheme.colorScheme.onPrimary
                )
                Spacer(Modifier.width(8.dp))
                Text("Procesando...")
            } else {
                Icon(
                    imageVector = SpeIcons.Camera,
                    contentDescription = null,
                    modifier = Modifier.size(18.dp)
                )
                Spacer(Modifier.width(8.dp))
                Text("Capturar rostro")
            }
        }
    } else {
        Surface(
            modifier = Modifier.fillMaxWidth(),
            shape = RoundedCornerShape(12.dp),
            color = spe.base200,
            border = BorderStroke(1.dp, spe.divider)
        ) {
            Text(
                text = "La cámara no está disponible en este momento. Puedes elegir una fotografía desde tu galería.",
                style = MaterialTheme.typography.bodyMedium,
                color = spe.mutedText,
                modifier = Modifier.padding(16.dp)
            )
        }
    }

    OutlinedButton(
        onClick = onPickFromGallery,
        enabled = !isBusy && !isTakingPhoto,
        shape = RoundedCornerShape(10.dp),
        modifier = Modifier
            .fillMaxWidth()
            .height(46.dp)
    ) {
        Text("Elegir foto de galería")
    }
}

@Composable
private fun FaceGuideOverlay(
    guideColor: Color,
    modifier: Modifier = Modifier
) {
    Canvas(modifier = modifier) {
        val ovalWidth = size.width * 0.62f
        val ovalHeight = size.height * 0.56f
        val left = (size.width - ovalWidth) / 2f
        val top = (size.height - ovalHeight) / 2f - size.height * 0.04f

        drawOval(
            color = Color.White.copy(alpha = 0.85f),
            topLeft = Offset(left, top),
            size = Size(ovalWidth, ovalHeight),
            style = Stroke(
                width = 3.dp.toPx(),
                pathEffect = PathEffect.dashPathEffect(floatArrayOf(18f, 12f), 0f)
            )
        )
        drawRoundRect(
            color = guideColor.copy(alpha = 0.25f),
            topLeft = Offset(left - 6.dp.toPx(), top - 6.dp.toPx()),
            size = Size(ovalWidth + 12.dp.toPx(), ovalHeight + 12.dp.toPx()),
            cornerRadius = CornerRadius(ovalWidth / 2f, ovalWidth / 2f),
            style = Stroke(width = 1.5.dp.toPx())
        )
    }
}

private fun hasPermission(context: Context, permission: String): Boolean =
    ContextCompat.checkSelfPermission(context, permission) == PackageManager.PERMISSION_GRANTED
