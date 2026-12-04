package com.electronicloans.electronicloansapp.presentation.dashboard

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.electronicloans.electronicloansapp.domain.model.AppModule
import com.electronicloans.electronicloansapp.domain.model.AppNavigationConfig
import com.electronicloans.electronicloansapp.presentation.common.SpeIcons
import com.electronicloans.electronicloansapp.ui.theme.SpeTheme

@Composable
fun DashboardScreen(
    state: DashboardUiState,
    onNavigateModule: (AppModule) -> Unit,
    onNavigateEspNfc: () -> Unit,
    onNavigateFaceId: () -> Unit
) {
    val spe = SpeTheme.colors
    val user = state.session?.user

    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        // Tarjeta de bienvenida con avatar e insignia de rol
        Surface(
            modifier = Modifier.fillMaxWidth(),
            shape = RoundedCornerShape(16.dp),
            color = spe.base300,
            shadowElevation = 2.dp
        ) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(18.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(14.dp)
            ) {
                Box(
                    modifier = Modifier
                        .size(52.dp)
                        .clip(CircleShape)
                        .background(MaterialTheme.colorScheme.primary),
                    contentAlignment = Alignment.Center
                ) {
                    Text(
                        text = AppNavigationConfig.userInitials(user),
                        style = MaterialTheme.typography.titleMedium,
                        color = MaterialTheme.colorScheme.onPrimary,
                        fontWeight = FontWeight.Bold
                    )
                }

                Column(
                    modifier = Modifier.weight(1f),
                    verticalArrangement = Arrangement.spacedBy(4.dp)
                ) {
                    Text(
                        text = "Hola, ${user?.name.orEmpty()} ${user?.lastName.orEmpty()}".trim(),
                        style = MaterialTheme.typography.titleLarge
                    )
                    Text(
                        text = user?.email.orEmpty(),
                        style = MaterialTheme.typography.bodyMedium,
                        color = spe.mutedText
                    )
                    Surface(
                        shape = RoundedCornerShape(999.dp),
                        color = if (state.isAdmin) MaterialTheme.colorScheme.primary else spe.accent
                    ) {
                        Text(
                            text = if (state.isAdmin) "Administrador" else "Estudiante",
                            style = MaterialTheme.typography.labelSmall,
                            color = MaterialTheme.colorScheme.onPrimary,
                            modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp)
                        )
                    }
                }
            }
        }

        // Módulos organizados igual que el sidebar de la web
        state.sections.forEach { section ->
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text(
                    text = section.title.uppercase(),
                    style = MaterialTheme.typography.labelMedium,
                    color = spe.mutedText,
                    letterSpacing = 0.8.sp,
                    modifier = Modifier.padding(horizontal = 4.dp)
                )
                section.items.forEach { module ->
                    DashboardModuleCard(
                        title = module.title,
                        subtitle = module.subtitle,
                        icon = SpeIcons.forModule(module),
                        onClick = { onNavigateModule(module) }
                    )
                }
                if (!state.isAdmin && section.title == "Operación") {
                    DashboardModuleCard(
                        title = "Acceso ESP32 (NFC)",
                        subtitle = "Usa el NFC de tu celular como tarjeta para entrar a la estación",
                        icon = SpeIcons.Nfc,
                        onClick = onNavigateEspNfc
                    )
                    DashboardModuleCard(
                        title = "Registro facial (FaceID)",
                        subtitle = "Registra tu rostro para iniciar sesión con FaceID en la estación",
                        icon = SpeIcons.FaceId,
                        onClick = onNavigateFaceId
                    )
                }
            }
        }
    }
}

@Composable
private fun DashboardModuleCard(
    title: String,
    subtitle: String,
    icon: ImageVector,
    onClick: () -> Unit
) {
    val spe = SpeTheme.colors
    Surface(
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(14.dp))
            .clickable(onClick = onClick),
        shape = RoundedCornerShape(14.dp),
        color = spe.card,
        border = BorderStroke(1.dp, spe.divider),
        shadowElevation = 1.dp
    ) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(16.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            Surface(
                shape = RoundedCornerShape(12.dp),
                color = spe.base200,
                modifier = Modifier.size(44.dp)
            ) {
                Box(contentAlignment = Alignment.Center) {
                    Icon(
                        imageVector = icon,
                        contentDescription = null,
                        tint = MaterialTheme.colorScheme.primary,
                        modifier = Modifier.size(22.dp)
                    )
                }
            }
            Column(modifier = Modifier.weight(1f)) {
                Text(
                    text = title,
                    style = MaterialTheme.typography.titleMedium
                )
                Text(
                    text = subtitle,
                    style = MaterialTheme.typography.bodyMedium,
                    color = spe.mutedText
                )
            }
            Text(
                text = "›",
                style = MaterialTheme.typography.headlineSmall,
                color = spe.mutedText
            )
        }
    }
}
