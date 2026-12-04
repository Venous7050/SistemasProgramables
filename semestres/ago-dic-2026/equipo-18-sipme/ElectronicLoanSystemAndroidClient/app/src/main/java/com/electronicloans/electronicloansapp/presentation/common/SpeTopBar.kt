package com.electronicloans.electronicloansapp.presentation.common

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.electronicloans.electronicloansapp.data.dto.UserDto
import com.electronicloans.electronicloansapp.domain.model.AppNavigationConfig
import com.electronicloans.electronicloansapp.ui.theme.SpeTheme

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun SpeTopBar(
    title: String,
    user: UserDto?,
    isDarkTheme: Boolean,
    onOpenDrawer: () -> Unit,
    onToggleTheme: () -> Unit,
    onLogout: () -> Unit
) {
    val spe = SpeTheme.colors
    var profileMenuOpen by remember { mutableStateOf(false) }

    Column {
        TopAppBar(
            colors = TopAppBarDefaults.topAppBarColors(
                containerColor = spe.base100,
                titleContentColor = MaterialTheme.colorScheme.onBackground
            ),
            navigationIcon = {
                IconButton(onClick = onOpenDrawer) {
                    Icon(
                        imageVector = SpeIcons.Menu,
                        contentDescription = "Abrir menú"
                    )
                }
            },
            title = {
                Text(
                    text = title,
                    style = MaterialTheme.typography.titleLarge,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis
                )
            },
            actions = {
                IconButton(onClick = onToggleTheme) {
                    Icon(
                        imageVector = if (isDarkTheme) SpeIcons.Sun else SpeIcons.Moon,
                        contentDescription = "Cambiar tema"
                    )
                }

                Box {
                    Row(
                        modifier = Modifier
                            .clip(CircleShape)
                            .clickable { profileMenuOpen = true }
                            .padding(horizontal = 8.dp, vertical = 4.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        Box(
                            modifier = Modifier
                                .size(36.dp)
                                .clip(CircleShape)
                                .background(MaterialTheme.colorScheme.primary),
                            contentAlignment = Alignment.Center
                        ) {
                            Text(
                                text = AppNavigationConfig.userInitials(user),
                                color = MaterialTheme.colorScheme.onPrimary,
                                style = MaterialTheme.typography.labelMedium,
                                fontWeight = FontWeight.Bold
                            )
                        }
                    }

                    DropdownMenu(
                        expanded = profileMenuOpen,
                        onDismissRequest = { profileMenuOpen = false }
                    ) {
                        if (user != null) {
                            Column(
                                modifier = Modifier
                                    .widthIn(min = 200.dp)
                                    .padding(horizontal = 16.dp, vertical = 10.dp)
                            ) {
                                Text(
                                    text = "${user.name} ${user.lastName}".trim(),
                                    style = MaterialTheme.typography.bodyMedium,
                                    fontWeight = FontWeight.SemiBold
                                )
                                Text(
                                    text = user.email,
                                    style = MaterialTheme.typography.labelSmall,
                                    color = spe.mutedText
                                )
                            }
                            HorizontalDivider(color = spe.divider)
                        }
                        DropdownMenuItem(
                            text = { Text("Cerrar sesión") },
                            leadingIcon = {
                                Icon(
                                    imageVector = SpeIcons.Logout,
                                    contentDescription = null,
                                    modifier = Modifier.size(18.dp)
                                )
                            },
                            onClick = {
                                profileMenuOpen = false
                                onLogout()
                            }
                        )
                    }
                }
            }
        )
        HorizontalDivider(color = spe.divider)
    }
}
