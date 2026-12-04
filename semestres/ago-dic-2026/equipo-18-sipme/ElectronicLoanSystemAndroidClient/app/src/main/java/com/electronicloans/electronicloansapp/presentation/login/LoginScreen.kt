package com.electronicloans.electronicloansapp.presentation.login

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.electronicloans.electronicloansapp.R
import com.electronicloans.electronicloansapp.presentation.common.SpeAlertError
import com.electronicloans.electronicloansapp.presentation.common.SpeBrandLogo
import com.electronicloans.electronicloansapp.presentation.common.SpeLabeledField
import com.electronicloans.electronicloansapp.ui.theme.SpeTheme

@Composable
fun LoginScreen(
    state: LoginUiState,
    onEmailChange: (String) -> Unit,
    onPasswordChange: (String) -> Unit,
    onLogin: () -> Unit,
    onRetrySession: () -> Unit,
    onDismissError: () -> Unit
) {
    val spe = SpeTheme.colors

    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(spe.base100)
    ) {
        Column(
            modifier = Modifier
                .fillMaxSize()
                .verticalScroll(rememberScrollState())
                .imePadding()
        ) {
            // Cabecera visual inspirada en el panel izquierdo de login-page.html
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .height(210.dp)
            ) {
                Image(
                    painter = painterResource(id = R.drawable.login_bg),
                    contentDescription = null,
                    contentScale = ContentScale.Crop,
                    modifier = Modifier.fillMaxSize()
                )
                Box(
                    modifier = Modifier
                        .fillMaxSize()
                        .background(Color.Black.copy(alpha = 0.35f))
                )
            }

            // Tarjeta centrada tipo login-page.html
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(horizontal = 20.dp)
                    .offset(y = (-44).dp),
                contentAlignment = Alignment.TopCenter
            ) {
                Surface(
                    modifier = Modifier
                        .widthIn(max = 420.dp)
                        .fillMaxWidth(),
                    shape = RoundedCornerShape(16.dp),
                    color = spe.card,
                    border = BorderStroke(1.dp, spe.divider),
                    shadowElevation = 6.dp
                ) {
                    Column(
                        modifier = Modifier.padding(22.dp),
                        verticalArrangement = Arrangement.spacedBy(14.dp)
                    ) {
                        Column(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalAlignment = Alignment.CenterHorizontally,
                            verticalArrangement = Arrangement.spacedBy(10.dp)
                        ) {
                            SpeBrandLogo(size = 72.dp)
                            Column(horizontalAlignment = Alignment.CenterHorizontally) {
                                Text(
                                    text = "Sistema SPE",
                                    style = MaterialTheme.typography.titleLarge,
                                    fontWeight = FontWeight.Bold,
                                    textAlign = TextAlign.Center
                                )
                                Text(
                                    text = "Préstamo de material electrónico",
                                    style = MaterialTheme.typography.labelSmall,
                                    color = spe.mutedText,
                                    textAlign = TextAlign.Center
                                )
                            }
                        }

                        HorizontalDivider(color = spe.divider)

                        Text(
                            text = "Iniciar sesión",
                            style = MaterialTheme.typography.titleMedium
                        )

                        if (state.isCheckingSession) {
                            Column(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .padding(vertical = 20.dp),
                                horizontalAlignment = Alignment.CenterHorizontally,
                                verticalArrangement = Arrangement.spacedBy(12.dp)
                            ) {
                                CircularProgressIndicator()
                                Text(
                                    text = "Verificando tu sesión...",
                                    style = MaterialTheme.typography.bodyMedium,
                                    color = spe.mutedText
                                )
                            }
                        } else {
                            state.errorMessage?.let { msg ->
                                SpeAlertError(message = msg, onDismiss = onDismissError)
                            }

                            if (state.hasSavedSession && state.errorMessage != null) {
                                OutlinedButton(
                                    onClick = onRetrySession,
                                    enabled = !state.isBusy,
                                    shape = RoundedCornerShape(10.dp),
                                    modifier = Modifier.fillMaxWidth()
                                ) {
                                    Text("Reintentar sesión guardada")
                                }
                            }

                            SpeLabeledField(
                                label = "Correo",
                                value = state.email,
                                onValueChange = onEmailChange,
                                placeholder = "example@mail.com",
                                enabled = !state.isBusy,
                                keyboardOptions = KeyboardOptions(
                                    keyboardType = KeyboardType.Email,
                                    imeAction = ImeAction.Next
                                )
                            )

                            Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                                Text(
                                    text = "Contraseña",
                                    style = MaterialTheme.typography.labelMedium,
                                    fontWeight = FontWeight.Bold
                                )
                                OutlinedTextField(
                                    value = state.password,
                                    onValueChange = onPasswordChange,
                                    placeholder = { Text("••••••••") },
                                    singleLine = true,
                                    enabled = !state.isBusy,
                                    visualTransformation = PasswordVisualTransformation(),
                                    keyboardOptions = KeyboardOptions(
                                        keyboardType = KeyboardType.Password,
                                        imeAction = ImeAction.Done
                                    ),
                                    keyboardActions = KeyboardActions(onDone = {
                                        if (state.email.isNotBlank() && state.password.isNotEmpty()) onLogin()
                                    }),
                                    shape = RoundedCornerShape(10.dp),
                                    colors = OutlinedTextFieldDefaults.colors(
                                        focusedContainerColor = spe.card,
                                        unfocusedContainerColor = spe.card
                                    ),
                                    modifier = Modifier.fillMaxWidth()
                                )
                            }

                            HorizontalDivider(color = spe.divider)

                            Button(
                                onClick = onLogin,
                                enabled = !state.isBusy && state.email.isNotBlank() && state.password.isNotEmpty(),
                                shape = RoundedCornerShape(10.dp),
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .height(48.dp)
                            ) {
                                if (state.isBusy) {
                                    CircularProgressIndicator(
                                        modifier = Modifier.size(20.dp),
                                        strokeWidth = 2.dp,
                                        color = MaterialTheme.colorScheme.onPrimary
                                    )
                                    Spacer(Modifier.width(10.dp))
                                    Text("Ingresando...")
                                } else {
                                    Text("Iniciar sesión")
                                }
                            }
                        }
                    }
                }
            }
            Spacer(Modifier.navigationBarsPadding())
        }
    }
}
