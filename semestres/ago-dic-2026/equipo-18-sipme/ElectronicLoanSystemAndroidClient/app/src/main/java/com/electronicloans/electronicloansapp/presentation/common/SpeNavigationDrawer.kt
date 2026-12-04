package com.electronicloans.electronicloansapp.presentation.common

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.electronicloans.electronicloansapp.domain.model.AppModule
import com.electronicloans.electronicloansapp.domain.model.AppNavigationConfig
import com.electronicloans.electronicloansapp.ui.theme.SpeTheme

@Composable
fun SpeNavigationDrawerContent(
    role: String,
    activeModule: AppModule?,
    isEspNfcSelected: Boolean,
    isFaceIdSelected: Boolean,
    onSelectModule: (AppModule) -> Unit,
    onSelectEspNfc: () -> Unit,
    onSelectFaceId: () -> Unit
) {
    val spe = SpeTheme.colors
    val sections = AppNavigationConfig.visibleSections(role)
    val isStudent = role == "Student"

    ModalDrawerSheet(
        drawerContainerColor = spe.base200,
        modifier = Modifier.width(292.dp)
    ) {
        Column(
            modifier = Modifier
                .fillMaxHeight()
                .background(spe.base200)
        ) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .height(64.dp)
                    .padding(horizontal = 16.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                SpeBrandLogo(size = 40.dp)
                Column {
                    Text(
                        text = "Sistema SPE",
                        style = MaterialTheme.typography.titleMedium,
                        fontWeight = FontWeight.Bold
                    )
                    Text(
                        text = "Préstamo de material",
                        style = MaterialTheme.typography.labelSmall,
                        color = spe.mutedText
                    )
                }
            }
            HorizontalDivider(color = spe.divider)

            Column(
                modifier = Modifier
                    .weight(1f)
                    .verticalScroll(rememberScrollState())
                    .padding(horizontal = 10.dp, vertical = 12.dp),
                verticalArrangement = Arrangement.spacedBy(4.dp)
            ) {
                sections.forEachIndexed { index, section ->
                    if (index > 0) Spacer(Modifier.height(8.dp))
                    Text(
                        text = section.title.uppercase(),
                        style = MaterialTheme.typography.labelSmall,
                        fontWeight = FontWeight.Bold,
                        color = spe.mutedText,
                        letterSpacing = 0.8.sp,
                        modifier = Modifier.padding(horizontal = 14.dp, vertical = 6.dp)
                    )
                    section.items.forEach { module ->
                        val selected = !isEspNfcSelected && !isFaceIdSelected && module == activeModule
                        DrawerNavItem(
                            label = module.title,
                            icon = SpeIcons.forModule(module),
                            selected = selected,
                            onClick = { onSelectModule(module) }
                        )
                    }
                    if (isStudent && section.title == "Operación") {
                        DrawerNavItem(
                            label = "Acceso ESP32 (NFC)",
                            icon = SpeIcons.Nfc,
                            selected = isEspNfcSelected,
                            onClick = onSelectEspNfc
                        )
                        DrawerNavItem(
                            label = "Registro facial (FaceID)",
                            icon = SpeIcons.FaceId,
                            selected = isFaceIdSelected,
                            onClick = onSelectFaceId
                        )
                    }
                }
            }

            HorizontalDivider(color = spe.divider)
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(16.dp)
            ) {
                Text(
                    text = "Sistema de Préstamo de Material",
                    style = MaterialTheme.typography.labelSmall,
                    color = spe.mutedText
                )
            }
        }
    }
}

@Composable
private fun DrawerNavItem(
    label: String,
    icon: androidx.compose.ui.graphics.vector.ImageVector,
    selected: Boolean,
    onClick: () -> Unit
) {
    val spe = SpeTheme.colors
    NavigationDrawerItem(
        selected = selected,
        onClick = onClick,
        icon = {
            Icon(
                imageVector = icon,
                contentDescription = null,
                modifier = Modifier.size(20.dp)
            )
        },
        label = {
            Text(
                text = label,
                style = MaterialTheme.typography.bodyMedium,
                fontWeight = if (selected) FontWeight.SemiBold else FontWeight.Normal
            )
        },
        shape = RoundedCornerShape(10.dp),
        colors = NavigationDrawerItemDefaults.colors(
            selectedContainerColor = MaterialTheme.colorScheme.primary,
            selectedIconColor = MaterialTheme.colorScheme.onPrimary,
            selectedTextColor = MaterialTheme.colorScheme.onPrimary,
            unselectedContainerColor = spe.base200,
            unselectedIconColor = MaterialTheme.colorScheme.onSurfaceVariant,
            unselectedTextColor = MaterialTheme.colorScheme.onSurface
        )
    )
}
