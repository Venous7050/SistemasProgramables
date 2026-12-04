package com.electronicloans.electronicloansapp.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color

@Immutable
data class SpeExtendedColors(
    val base100: Color,
    val base200: Color,
    val base300: Color,
    val card: Color,
    val mutedText: Color,
    val divider: Color,
    val successContainer: Color,
    val onSuccessContainer: Color,
    val warningContainer: Color,
    val onWarningContainer: Color,
    val accent: Color,
    val onAccent: Color
)

private val LightExtendedColors = SpeExtendedColors(
    base100 = SilkBase100,
    base200 = SilkBase200,
    base300 = SilkBase300,
    card = SilkCard,
    mutedText = SilkMuted,
    divider = SilkOutline,
    successContainer = SuccessContainerLight,
    onSuccessContainer = SuccessContentLight,
    warningContainer = WarningContainerLight,
    onWarningContainer = WarningContentLight,
    accent = SilkSecondary,
    onAccent = SilkOnSecondary
)

private val DarkExtendedColors = SpeExtendedColors(
    base100 = DarkBase100,
    base200 = DarkBase200,
    base300 = DarkBase300,
    card = DarkCard,
    mutedText = DarkMuted,
    divider = DarkOutline,
    successContainer = SuccessContainerDark,
    onSuccessContainer = SuccessContentDark,
    warningContainer = WarningContainerDark,
    onWarningContainer = WarningContentDark,
    accent = DarkPrimary,
    onAccent = DarkOnPrimary
)

val LocalSpeColors = staticCompositionLocalOf { LightExtendedColors }

object SpeTheme {
    val colors: SpeExtendedColors
        @Composable get() = LocalSpeColors.current
}

private val LightColorScheme = lightColorScheme(
    primary = SilkPrimary,
    onPrimary = SilkOnPrimary,
    primaryContainer = SilkBase300,
    onPrimaryContainer = SilkContent,
    secondary = SilkSecondary,
    onSecondary = SilkOnSecondary,
    secondaryContainer = Color(0xFFE0E7FF),
    onSecondaryContainer = Color(0xFF312E81),
    background = SilkBase100,
    onBackground = SilkContent,
    surface = SilkCard,
    onSurface = SilkContent,
    surfaceVariant = SilkBase200,
    onSurfaceVariant = SilkMuted,
    outline = SilkOutline,
    outlineVariant = SilkBase300,
    error = ErrorLight,
    onError = Color.White,
    errorContainer = ErrorContainerLight,
    onErrorContainer = OnErrorContainerLight
)

private val DarkColorScheme = darkColorScheme(
    primary = DarkPrimary,
    onPrimary = DarkOnPrimary,
    primaryContainer = Color(0xFF312E81),
    onPrimaryContainer = Color(0xFFE0E7FF),
    secondary = DarkSecondary,
    onSecondary = DarkOnSecondary,
    secondaryContainer = DarkBase300,
    onSecondaryContainer = DarkContent,
    background = DarkBase100,
    onBackground = DarkContent,
    surface = DarkCard,
    onSurface = DarkContent,
    surfaceVariant = DarkBase200,
    onSurfaceVariant = DarkMuted,
    outline = DarkOutline,
    outlineVariant = DarkBase300,
    error = ErrorDark,
    onError = Color(0xFF450A0A),
    errorContainer = ErrorContainerDark,
    onErrorContainer = OnErrorContainerDark
)

@Composable
fun ElectronicLoansAppTheme(
    darkTheme: Boolean = isSystemInDarkTheme(),
    content: @Composable () -> Unit
) {
    val colorScheme = if (darkTheme) DarkColorScheme else LightColorScheme
    val extendedColors = if (darkTheme) DarkExtendedColors else LightExtendedColors

    CompositionLocalProvider(LocalSpeColors provides extendedColors) {
        MaterialTheme(
            colorScheme = colorScheme,
            typography = Typography,
            content = content
        )
    }
}
