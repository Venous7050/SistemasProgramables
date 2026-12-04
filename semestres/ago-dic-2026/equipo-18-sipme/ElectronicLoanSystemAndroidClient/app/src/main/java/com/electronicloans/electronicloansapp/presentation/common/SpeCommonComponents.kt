package com.electronicloans.electronicloansapp.presentation.common

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.electronicloans.electronicloansapp.ui.theme.SpeTheme

@Composable
fun SpeAlertError(
    message: String,
    modifier: Modifier = Modifier,
    onDismiss: (() -> Unit)? = null
) {
    Surface(
        modifier = modifier.fillMaxWidth(),
        shape = RoundedCornerShape(12.dp),
        color = MaterialTheme.colorScheme.errorContainer,
        border = BorderStroke(1.dp, MaterialTheme.colorScheme.error.copy(alpha = 0.35f))
    ) {
        Row(
            modifier = Modifier.padding(horizontal = 14.dp, vertical = 12.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            Text(
                text = message,
                color = MaterialTheme.colorScheme.onErrorContainer,
                style = MaterialTheme.typography.bodyMedium,
                modifier = Modifier.weight(1f)
            )
            if (onDismiss != null) {
                IconButton(onClick = onDismiss, modifier = Modifier.size(28.dp)) {
                    Icon(
                        imageVector = SpeIcons.Close,
                        contentDescription = "Cerrar alerta",
                        tint = MaterialTheme.colorScheme.onErrorContainer,
                        modifier = Modifier.size(16.dp)
                    )
                }
            }
        }
    }
}

@Composable
fun SpeListSectionCard(
    sectionLabel: String,
    actionLabel: String? = null,
    actionEnabled: Boolean = true,
    onActionClick: (() -> Unit)? = null,
    onRefreshClick: (() -> Unit)? = null,
    isLoading: Boolean = false,
    searchQuery: String? = null,
    onSearchQueryChange: ((String) -> Unit)? = null,
    onSearchSubmit: (() -> Unit)? = null,
    searchPlaceholder: String = "Buscar por nombre...",
    content: @Composable ColumnScope.() -> Unit
) {
    val spe = SpeTheme.colors
    Surface(
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(16.dp),
        color = spe.base300,
        tonalElevation = 1.dp,
        shadowElevation = 2.dp
    ) {
        Column(modifier = Modifier.fillMaxWidth()) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(horizontal = 16.dp, vertical = 12.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                Text(
                    text = sectionLabel.uppercase(),
                    style = MaterialTheme.typography.labelMedium,
                    color = MaterialTheme.colorScheme.onSurface.copy(alpha = 0.65f),
                    letterSpacing = 0.8.sp
                )
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    if (onRefreshClick != null) {
                        IconButton(
                            onClick = onRefreshClick,
                            enabled = !isLoading,
                            modifier = Modifier.size(36.dp)
                        ) {
                            Icon(
                                imageVector = SpeIcons.Refresh,
                                contentDescription = "Actualizar",
                                modifier = Modifier.size(18.dp)
                            )
                        }
                    }
                    if (actionLabel != null && onActionClick != null) {
                        Button(
                            onClick = onActionClick,
                            enabled = actionEnabled && !isLoading,
                            shape = RoundedCornerShape(10.dp),
                            contentPadding = PaddingValues(horizontal = 14.dp, vertical = 8.dp)
                        ) {
                            Icon(
                                imageVector = SpeIcons.Plus,
                                contentDescription = null,
                                modifier = Modifier.size(16.dp)
                            )
                            Spacer(Modifier.width(6.dp))
                            Text(actionLabel)
                        }
                    }
                }
            }

            if (searchQuery != null && onSearchQueryChange != null && onSearchSubmit != null) {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(start = 12.dp, end = 12.dp, bottom = 12.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    OutlinedTextField(
                        value = searchQuery,
                        onValueChange = onSearchQueryChange,
                        placeholder = { Text(searchPlaceholder) },
                        singleLine = true,
                        enabled = !isLoading,
                        leadingIcon = {
                            Icon(
                                imageVector = SpeIcons.Search,
                                contentDescription = null,
                                modifier = Modifier.size(18.dp)
                            )
                        },
                        keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
                        keyboardActions = KeyboardActions(onSearch = { onSearchSubmit() }),
                        shape = RoundedCornerShape(10.dp),
                        colors = OutlinedTextFieldDefaults.colors(
                            focusedContainerColor = spe.card,
                            unfocusedContainerColor = spe.card
                        ),
                        modifier = Modifier.weight(1f)
                    )
                    FilledTonalButton(
                        onClick = onSearchSubmit,
                        enabled = !isLoading,
                        shape = RoundedCornerShape(10.dp),
                        modifier = Modifier.height(52.dp)
                    ) {
                        Text("Buscar")
                    }
                }
            }

            if (isLoading) {
                LinearProgressIndicator(modifier = Modifier.fillMaxWidth())
            }

            Surface(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(horizontal = 8.dp)
                    .padding(bottom = 8.dp),
                shape = RoundedCornerShape(12.dp),
                color = spe.card
            ) {
                Column(modifier = Modifier.fillMaxWidth(), content = content)
            }
        }
    }
}

@Composable
fun SpePaginationBar(
    currentPage: Int,
    totalPages: Int,
    isLoading: Boolean,
    onPrevious: () -> Unit,
    onNext: () -> Unit,
    modifier: Modifier = Modifier
) {
    val spe = SpeTheme.colors
    val safeTotal = totalPages.coerceAtLeast(1)
    Surface(
        modifier = modifier,
        shape = RoundedCornerShape(10.dp),
        color = spe.base200,
        border = BorderStroke(1.dp, spe.divider)
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            TextButton(
                onClick = onPrevious,
                enabled = !isLoading && currentPage > 1,
                shape = RoundedCornerShape(topStart = 10.dp, bottomStart = 10.dp)
            ) {
                Text("«", fontWeight = FontWeight.Bold)
            }
            VerticalDivider(modifier = Modifier.height(24.dp), color = spe.divider)
            Text(
                text = "Página $currentPage de $safeTotal",
                style = MaterialTheme.typography.bodyMedium,
                fontWeight = FontWeight.Medium,
                modifier = Modifier.padding(horizontal = 16.dp, vertical = 10.dp)
            )
            VerticalDivider(modifier = Modifier.height(24.dp), color = spe.divider)
            TextButton(
                onClick = onNext,
                enabled = !isLoading && currentPage < safeTotal,
                shape = RoundedCornerShape(topEnd = 10.dp, bottomEnd = 10.dp)
            ) {
                Text("»", fontWeight = FontWeight.Bold)
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun SpeFormSheet(
    title: String,
    subtitle: String? = null,
    onDismiss: () -> Unit,
    scrollable: Boolean = true,
    content: @Composable ColumnScope.() -> Unit
) {
    val spe = SpeTheme.colors
    val sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true)
    ModalBottomSheet(
        onDismissRequest = onDismiss,
        sheetState = sheetState,
        containerColor = spe.base200,
        dragHandle = null
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .navigationBarsPadding()
                .imePadding()
        ) {
            // Cabecera idéntica a rigth-slide.html
            Surface(color = spe.base100, tonalElevation = 2.dp) {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(horizontal = 16.dp, vertical = 12.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.SpaceBetween
                ) {
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(12.dp)
                    ) {
                        SpeBrandLogo(size = 38.dp)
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
                    IconButton(onClick = onDismiss) {
                        Icon(
                            imageVector = SpeIcons.Close,
                            contentDescription = "Cerrar panel"
                        )
                    }
                }
            }
            HorizontalDivider(color = spe.divider)

            val bodyModifier = Modifier
                .fillMaxWidth()
                .let { if (scrollable) it.verticalScroll(rememberScrollState()) else it }
                .padding(16.dp)

            Column(modifier = bodyModifier, verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
                    Text(text = title, style = MaterialTheme.typography.titleLarge)
                    if (!subtitle.isNullOrBlank()) {
                        Text(
                            text = subtitle,
                            style = MaterialTheme.typography.bodyMedium,
                            color = spe.mutedText
                        )
                    }
                }
                content()
            }
        }
    }
}

@Composable
fun <T> SpeSearchSelectField(
    label: String,
    selectedText: String?,
    placeholder: String,
    items: List<T>,
    itemTitle: (T) -> String,
    itemSubtitle: (T) -> String? = { null },
    enabled: Boolean = true,
    isLoading: Boolean = false,
    onOpen: (() -> Unit)? = null,
    onSelect: (T) -> Unit
) {
    val spe = SpeTheme.colors
    var open by remember { mutableStateOf(false) }
    var filter by remember { mutableStateOf("") }

    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Text(
            text = label,
            style = MaterialTheme.typography.labelMedium,
            fontWeight = FontWeight.Bold
        )
        Surface(
            modifier = Modifier
                .fillMaxWidth()
                .clip(RoundedCornerShape(10.dp))
                .border(1.dp, spe.divider, RoundedCornerShape(10.dp))
                .clickable(enabled = enabled) {
                    onOpen?.invoke()
                    open = true
                },
            color = spe.card
        ) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(horizontal = 14.dp, vertical = 14.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                Text(
                    text = selectedText ?: placeholder,
                    style = MaterialTheme.typography.bodyMedium,
                    color = if (selectedText != null) MaterialTheme.colorScheme.onSurface else spe.mutedText,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.weight(1f)
                )
                Icon(
                    imageVector = SpeIcons.Search,
                    contentDescription = null,
                    tint = spe.mutedText,
                    modifier = Modifier.size(18.dp)
                )
            }
        }
    }

    if (open) {
        AlertDialog(
            onDismissRequest = { open = false; filter = "" },
            title = { Text(label) },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    OutlinedTextField(
                        value = filter,
                        onValueChange = { filter = it },
                        placeholder = { Text("Filtrar resultados...") },
                        singleLine = true,
                        leadingIcon = {
                            Icon(SpeIcons.Search, contentDescription = null, modifier = Modifier.size(18.dp))
                        },
                        modifier = Modifier.fillMaxWidth()
                    )
                    if (isLoading) {
                        Box(
                            modifier = Modifier
                                .fillMaxWidth()
                                .padding(20.dp),
                            contentAlignment = Alignment.Center
                        ) {
                            CircularProgressIndicator(modifier = Modifier.size(28.dp))
                        }
                    } else {
                        val matches = remember(items, filter) {
                            val q = filter.trim()
                            if (q.isEmpty()) items
                            else items.filter { item ->
                                itemTitle(item).contains(q, ignoreCase = true) ||
                                    (itemSubtitle(item)?.contains(q, ignoreCase = true) == true)
                            }
                        }
                        LazyColumn(modifier = Modifier.heightIn(max = 320.dp)) {
                            if (matches.isEmpty()) {
                                item {
                                    Text(
                                        text = "Sin resultados",
                                        style = MaterialTheme.typography.bodyMedium,
                                        color = spe.mutedText,
                                        modifier = Modifier.padding(16.dp)
                                    )
                                }
                            } else {
                                items(matches) { item ->
                                    Column(
                                        modifier = Modifier
                                            .fillMaxWidth()
                                            .clip(RoundedCornerShape(8.dp))
                                            .clickable {
                                                onSelect(item)
                                                open = false
                                                filter = ""
                                            }
                                            .padding(horizontal = 10.dp, vertical = 10.dp)
                                    ) {
                                        Text(
                                            text = itemTitle(item),
                                            style = MaterialTheme.typography.bodyMedium,
                                            fontWeight = FontWeight.Medium
                                        )
                                        itemSubtitle(item)?.let { sub ->
                                            Text(
                                                text = sub,
                                                style = MaterialTheme.typography.labelSmall,
                                                color = spe.mutedText
                                            )
                                        }
                                    }
                                    HorizontalDivider(color = spe.divider.copy(alpha = 0.5f))
                                }
                            }
                        }
                    }
                }
            },
            confirmButton = {
                TextButton(onClick = { open = false; filter = "" }) {
                    Text("Cerrar")
                }
            }
        )
    }
}

@Composable
fun SpeConfirmDialog(
    title: String,
    message: String,
    confirmLabel: String = "Confirmar",
    isDestructive: Boolean = false,
    onConfirm: () -> Unit,
    onDismiss: () -> Unit
) {
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(title) },
        text = { Text(message) },
        confirmButton = {
            Button(
                onClick = onConfirm,
                colors = if (isDestructive) {
                    ButtonDefaults.buttonColors(
                        containerColor = MaterialTheme.colorScheme.error,
                        contentColor = MaterialTheme.colorScheme.onError
                    )
                } else {
                    ButtonDefaults.buttonColors()
                }
            ) {
                Text(confirmLabel)
            }
        },
        dismissButton = {
            TextButton(onClick = onDismiss) {
                Text("Cancelar")
            }
        }
    )
}

@Composable
fun SpeLabeledField(
    label: String,
    value: String,
    onValueChange: (String) -> Unit,
    placeholder: String = "",
    enabled: Boolean = true,
    keyboardOptions: KeyboardOptions = KeyboardOptions.Default,
    visualTransformation: androidx.compose.ui.text.input.VisualTransformation =
        androidx.compose.ui.text.input.VisualTransformation.None,
    helperText: String? = null
) {
    val spe = SpeTheme.colors
    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Text(
            text = label,
            style = MaterialTheme.typography.labelMedium,
            fontWeight = FontWeight.Bold
        )
        OutlinedTextField(
            value = value,
            onValueChange = onValueChange,
            placeholder = if (placeholder.isNotEmpty()) ({ Text(placeholder) }) else null,
            singleLine = true,
            enabled = enabled,
            keyboardOptions = keyboardOptions,
            visualTransformation = visualTransformation,
            shape = RoundedCornerShape(10.dp),
            colors = OutlinedTextFieldDefaults.colors(
                focusedContainerColor = spe.card,
                unfocusedContainerColor = spe.card
            ),
            modifier = Modifier.fillMaxWidth()
        )
        if (!helperText.isNullOrBlank()) {
            Text(
                text = helperText,
                style = MaterialTheme.typography.labelSmall,
                color = spe.mutedText
            )
        }
    }
}

@Composable
fun SpeEmptyState(
    message: String,
    modifier: Modifier = Modifier
) {
    Box(
        modifier = modifier
            .fillMaxWidth()
            .padding(24.dp),
        contentAlignment = Alignment.Center
    ) {
        Text(
            text = message,
            style = MaterialTheme.typography.bodyMedium,
            color = SpeTheme.colors.mutedText
        )
    }
}
