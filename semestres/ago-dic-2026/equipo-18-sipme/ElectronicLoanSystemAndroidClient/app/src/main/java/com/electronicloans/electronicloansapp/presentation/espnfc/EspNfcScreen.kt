package com.electronicloans.electronicloansapp.presentation.espnfc

import android.content.Context
import android.content.ContextWrapper
import android.content.Intent
import android.content.pm.PackageManager
import android.nfc.NfcAdapter
import android.provider.Settings
import androidx.activity.ComponentActivity
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import com.electronicloans.electronicloansapp.presentation.common.*
import com.electronicloans.electronicloansapp.ui.theme.SpeTheme

private enum class HceHardwareStatus {
    READY,
    NFC_DISABLED,
    UNSUPPORTED
}

private tailrec fun Context.findActivity(): ComponentActivity? = when (this) {
    is ComponentActivity -> this
    is ContextWrapper -> baseContext.findActivity()
    else -> null
}

private fun checkHceHardware(context: Context): HceHardwareStatus {
    val hasHce = context.packageManager.hasSystemFeature(PackageManager.FEATURE_NFC_HOST_CARD_EMULATION)
    val adapter = NfcAdapter.getDefaultAdapter(context)
    return when {
        !hasHce || adapter == null -> HceHardwareStatus.UNSUPPORTED
        !adapter.isEnabled -> HceHardwareStatus.NFC_DISABLED
        else -> HceHardwareStatus.READY
    }
}

@Composable
fun EspNfcScreen(
    state: EspNfcUiState,
    studentFullName: String,
    onControlNumberChange: (String) -> Unit,
    onNipChange: (String) -> Unit,
    onSaveCard: () -> Unit,
    onToggleHce: (Boolean) -> Unit,
    onStartEditing: () -> Unit,
    onCancelEditing: () -> Unit,
    onStartWritingTag: () -> Unit,
    onCancelWritingTag: () -> Unit,
    onTagWriteResult: (NfcWriteResult) -> Unit,
    onUnlinkCard: () -> Unit,
    onDismissError: () -> Unit
) {
    val spe = SpeTheme.colors
    val context = LocalContext.current
    val activity = remember(context) { context.findActivity() }
    var hardwareStatus by remember(context) { mutableStateOf(checkHceHardware(context)) }

    DisposableEffect(activity) {
        if (activity == null) return@DisposableEffect onDispose {}
        val observer = LifecycleEventObserver { _, event ->
            if (event == Lifecycle.Event.ON_RESUME) {
                hardwareStatus = checkHceHardware(context)
            } else if (event == Lifecycle.Event.ON_PAUSE) {
                onCancelWritingTag()
            }
        }
        activity.lifecycle.addObserver(observer)
        onDispose { activity.lifecycle.removeObserver(observer) }
    }

    DisposableEffect(activity, state.isWritingTag, state.savedCard) {
        val credentials = state.savedCard
        if (activity == null || !state.isWritingTag || credentials == null) {
            return@DisposableEffect onDispose {}
        }
        val adapter = NfcAdapter.getDefaultAdapter(context)
        if (adapter == null || !adapter.isEnabled) {
            onTagWriteResult(
                NfcWriteResult.Error("Activa el NFC del teléfono para grabar una tarjeta o tag físico.")
            )
            return@DisposableEffect onDispose {}
        }

        val flags = NfcAdapter.FLAG_READER_NFC_A or
            NfcAdapter.FLAG_READER_NFC_B or
            NfcAdapter.FLAG_READER_NFC_F or
            NfcAdapter.FLAG_READER_NFC_V
        adapter.enableReaderMode(
            activity,
            { tag ->
                val result = NfcTagWriter.writeCredentialsToTag(tag, credentials)
                activity.runOnUiThread {
                    onTagWriteResult(result)
                }
            },
            flags,
            null
        )

        onDispose {
            runCatching { adapter.disableReaderMode(activity) }
        }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .imePadding()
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
                Text(
                    text = msg,
                    color = spe.onSuccessContainer,
                    style = MaterialTheme.typography.bodyMedium,
                    modifier = Modifier.padding(14.dp)
                )
            }
        }

        // Tarjeta de estado del hardware NFC/HCE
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
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(10.dp)
                    ) {
                        Icon(
                            imageVector = SpeIcons.Nfc,
                            contentDescription = null,
                            tint = MaterialTheme.colorScheme.primary,
                            modifier = Modifier.size(24.dp)
                        )
                        Column {
                            Text(
                                text = "Acceso ESP32 con NFC",
                                style = MaterialTheme.typography.titleLarge
                            )
                            Text(
                                text = "Emulación de tarjeta virtual (HCE)",
                                style = MaterialTheme.typography.bodyMedium,
                                color = spe.mutedText
                            )
                        }
                    }
                }

                Surface(
                    shape = RoundedCornerShape(999.dp),
                    color = when (hardwareStatus) {
                        HceHardwareStatus.READY -> spe.successContainer
                        HceHardwareStatus.NFC_DISABLED -> spe.warningContainer
                        HceHardwareStatus.UNSUPPORTED -> MaterialTheme.colorScheme.errorContainer
                    }
                ) {
                    Text(
                        text = when (hardwareStatus) {
                            HceHardwareStatus.READY -> "NFC / HCE disponible"
                            HceHardwareStatus.NFC_DISABLED -> "NFC desactivado en el teléfono"
                            HceHardwareStatus.UNSUPPORTED -> "Dispositivo sin soporte NFC HCE"
                        },
                        style = MaterialTheme.typography.labelSmall,
                        fontWeight = FontWeight.SemiBold,
                        color = when (hardwareStatus) {
                            HceHardwareStatus.READY -> spe.onSuccessContainer
                            HceHardwareStatus.NFC_DISABLED -> spe.onWarningContainer
                            HceHardwareStatus.UNSUPPORTED -> MaterialTheme.colorScheme.onErrorContainer
                        },
                        modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp)
                    )
                }

                if (hardwareStatus == HceHardwareStatus.NFC_DISABLED) {
                    OutlinedButton(
                        onClick = { context.startActivity(Intent(Settings.ACTION_NFC_SETTINGS)) },
                        shape = RoundedCornerShape(10.dp)
                    ) {
                        Text("Activar NFC en Ajustes")
                    }
                }
            }
        }

        // Tarjeta virtual configurada
        if (state.savedCard != null && !state.isEditing) {
            Surface(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(16.dp),
                color = if (state.isHceEnabled) MaterialTheme.colorScheme.primary else spe.card,
                border = BorderStroke(1.dp, spe.divider),
                shadowElevation = 4.dp
            ) {
                Column(
                    modifier = Modifier.padding(20.dp),
                    verticalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    val contentColor = if (state.isHceEnabled) {
                        MaterialTheme.colorScheme.onPrimary
                    } else {
                        MaterialTheme.colorScheme.onSurface
                    }

                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Row(
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(10.dp)
                        ) {
                            SpeBrandLogo(size = 38.dp)
                            Column {
                                Text(
                                    text = "CREDENCIAL VIRTUAL SPE",
                                    style = MaterialTheme.typography.labelSmall,
                                    fontWeight = FontWeight.Bold,
                                    color = contentColor.copy(alpha = 0.8f)
                                )
                                Text(
                                    text = studentFullName.ifBlank { "Estudiante" },
                                    style = MaterialTheme.typography.titleMedium,
                                    color = contentColor
                                )
                            }
                        }
                        Icon(
                            imageVector = SpeIcons.Nfc,
                            contentDescription = null,
                            tint = contentColor,
                            modifier = Modifier.size(28.dp)
                        )
                    }

                    HorizontalDivider(color = contentColor.copy(alpha = 0.2f))

                    Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
                        Text(
                            text = "NÚMERO DE CONTROL",
                            style = MaterialTheme.typography.labelSmall,
                            color = contentColor.copy(alpha = 0.7f)
                        )
                        Text(
                            text = state.savedCard.controlNumber,
                            style = MaterialTheme.typography.headlineSmall,
                            fontFamily = FontFamily.Monospace,
                            fontWeight = FontWeight.Bold,
                            color = contentColor
                        )
                    }

                    Text(
                        text = if (state.isHceEnabled) {
                            "Desbloquea tu celular y acerca la parte trasera al lector PN532 del ESP32 para iniciar sesión automáticamente."
                        } else {
                            "La emulación está pausada. Actívala abajo para usar tu celular como tarjeta."
                        },
                        style = MaterialTheme.typography.bodyMedium,
                        color = contentColor.copy(alpha = 0.85f)
                    )
                }
            }

            Surface(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(14.dp),
                color = spe.card,
                border = BorderStroke(1.dp, spe.divider)
            ) {
                Column(
                    modifier = Modifier.padding(16.dp),
                    verticalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Column(modifier = Modifier.weight(1f)) {
                            Text(
                                text = "Emulación NFC activa",
                                style = MaterialTheme.typography.bodyLarge,
                                fontWeight = FontWeight.SemiBold
                            )
                            Text(
                                text = "Permite que el ESP32 lea tu tarjeta virtual",
                                style = MaterialTheme.typography.labelSmall,
                                color = spe.mutedText
                            )
                        }
                        Switch(
                            checked = state.isHceEnabled,
                            onCheckedChange = onToggleHce,
                            enabled = hardwareStatus != HceHardwareStatus.UNSUPPORTED
                        )
                    }

                    HorizontalDivider(color = spe.divider)

                    if (state.isWritingTag) {
                        Surface(
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(12.dp),
                            color = MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.55f),
                            border = BorderStroke(1.dp, MaterialTheme.colorScheme.primary.copy(alpha = 0.35f))
                        ) {
                            Column(
                                modifier = Modifier.padding(14.dp),
                                verticalArrangement = Arrangement.spacedBy(10.dp)
                            ) {
                                Row(
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(10.dp)
                                ) {
                                    CircularProgressIndicator(
                                        modifier = Modifier.size(20.dp),
                                        strokeWidth = 2.dp
                                    )
                                    Text(
                                        text = "Esperando tarjeta física o tag NTAG...",
                                        style = MaterialTheme.typography.titleSmall,
                                        fontWeight = FontWeight.SemiBold
                                    )
                                }
                                Text(
                                    text = "Acerca tu tag NTAG213/215/216 o tarjeta NFC a la parte trasera del celular y mantenlo quieto un segundo.",
                                    style = MaterialTheme.typography.bodySmall,
                                    color = spe.mutedText
                                )
                                OutlinedButton(
                                    onClick = onCancelWritingTag,
                                    shape = RoundedCornerShape(10.dp),
                                    modifier = Modifier.fillMaxWidth()
                                ) {
                                    Text("Cancelar escritura")
                                }
                            }
                        }
                    } else {
                        Button(
                            onClick = onStartWritingTag,
                            enabled = hardwareStatus == HceHardwareStatus.READY,
                            shape = RoundedCornerShape(10.dp),
                            modifier = Modifier
                                .fillMaxWidth()
                                .height(46.dp)
                        ) {
                            Icon(
                                imageVector = SpeIcons.Nfc,
                                contentDescription = null,
                                modifier = Modifier.size(18.dp)
                            )
                            Spacer(Modifier.width(8.dp))
                            Text("Grabar en tarjeta o tag NTAG")
                        }
                    }

                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        OutlinedButton(
                            onClick = onStartEditing,
                            enabled = !state.isWritingTag,
                            shape = RoundedCornerShape(10.dp),
                            modifier = Modifier.weight(1f)
                        ) {
                            Text("Actualizar NIP")
                        }
                        OutlinedButton(
                            onClick = onUnlinkCard,
                            enabled = !state.isWritingTag,
                            shape = RoundedCornerShape(10.dp),
                            colors = ButtonDefaults.outlinedButtonColors(
                                contentColor = MaterialTheme.colorScheme.error
                            ),
                            modifier = Modifier.weight(1f)
                        ) {
                            Text("Desvincular")
                        }
                    }
                }
            }
        } else {
            // Formulario para vincular y validar Número de Control + NIP contra /api/auth/login/esp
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
                        text = if (state.savedCard == null) {
                            "Configura tu tarjeta virtual"
                        } else {
                            "Actualizar credenciales de acceso ESP32"
                        },
                        style = MaterialTheme.typography.titleMedium
                    )
                    Text(
                        text = "Ingresa tu Número de Control y NIP. Se validarán con el servidor y se guardarán cifrados con Android Keystore para usarlos al acercar tu celular al ESP32.",
                        style = MaterialTheme.typography.bodyMedium,
                        color = spe.mutedText
                    )

                    SpeLabeledField(
                        label = "Número de Control",
                        value = state.controlNumberInput,
                        onValueChange = onControlNumberChange,
                        placeholder = "21210001",
                        enabled = !state.isBusy,
                        keyboardOptions = KeyboardOptions(imeAction = ImeAction.Next)
                    )

                    SpeLabeledField(
                        label = "NIP",
                        value = state.nipInput,
                        onValueChange = onNipChange,
                        placeholder = "••••",
                        enabled = !state.isBusy,
                        visualTransformation = PasswordVisualTransformation(),
                        keyboardOptions = KeyboardOptions(
                            keyboardType = KeyboardType.Password,
                            imeAction = ImeAction.Done
                        ),
                        helperText = "El mismo NIP asignado a tu cuenta de estudiante (4 caracteres)."
                    )

                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        if (state.savedCard != null) {
                            OutlinedButton(
                                onClick = onCancelEditing,
                                enabled = !state.isBusy,
                                shape = RoundedCornerShape(10.dp),
                                modifier = Modifier
                                    .weight(1f)
                                    .height(48.dp)
                            ) {
                                Text("Cancelar")
                            }
                        }
                        Button(
                            onClick = onSaveCard,
                            enabled = !state.isBusy && state.controlNumberInput.isNotBlank() && state.nipInput.isNotBlank(),
                            shape = RoundedCornerShape(10.dp),
                            modifier = Modifier
                                .weight(1f)
                                .height(48.dp)
                        ) {
                            if (state.isBusy) {
                                CircularProgressIndicator(
                                    modifier = Modifier.size(18.dp),
                                    strokeWidth = 2.dp,
                                    color = MaterialTheme.colorScheme.onPrimary
                                )
                                Spacer(Modifier.width(8.dp))
                                Text("Validando...")
                            } else {
                                Text("Guardar y activar")
                            }
                        }
                    }
                }
            }
        }
    }
}
