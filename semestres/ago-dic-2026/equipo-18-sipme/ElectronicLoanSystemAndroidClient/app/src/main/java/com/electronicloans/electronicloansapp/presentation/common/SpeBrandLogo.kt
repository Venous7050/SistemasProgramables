package com.electronicloans.electronicloansapp.presentation.common

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.electronicloans.electronicloansapp.ui.theme.SpeTheme

/**
 * Emblema vectorial del Sistema SPE (cubo electrónico + microchip central),
 * adaptado a los temas claro (Silk) y oscuro (Dark) sin pérdida de nitidez.
 */
@Composable
fun SpeBrandLogo(
    size: Dp = 44.dp,
    modifier: Modifier = Modifier
) {
    val spe = SpeTheme.colors
    val primary = MaterialTheme.colorScheme.primary
    val accent = spe.accent
    val onBadge = Color.White
    val corner = size * 0.24f

    Box(
        modifier = modifier
            .size(size)
            .clip(RoundedCornerShape(corner))
            .background(
                Brush.linearGradient(
                    colors = listOf(primary, accent)
                )
            )
            .border(
                width = 1.dp,
                color = Color.White.copy(alpha = 0.2f),
                shape = RoundedCornerShape(corner)
            ),
        contentAlignment = Alignment.Center
    ) {
        Canvas(
            modifier = Modifier
                .fillMaxSize()
                .padding(size * 0.14f)
        ) {
            val w = this.size.width
            val h = this.size.height
            val cx = w / 2f
            val cy = h / 2f
            val r = minOf(w, h) * 0.45f
            val strokeWidth = (minOf(w, h) * 0.055f).coerceAtLeast(1.4f)

            // Hexágono exterior (cubo isométrico)
            val hex = Path().apply {
                moveTo(cx, cy - r)
                lineTo(cx + r * 0.866f, cy - r * 0.5f)
                lineTo(cx + r * 0.866f, cy + r * 0.5f)
                lineTo(cx, cy + r)
                lineTo(cx - r * 0.866f, cy + r * 0.5f)
                lineTo(cx - r * 0.866f, cy - r * 0.5f)
                close()
            }
            drawPath(
                path = hex,
                color = onBadge.copy(alpha = 0.92f),
                style = Stroke(width = strokeWidth, cap = StrokeCap.Round, join = StrokeJoin.Round)
            )

            // Líneas de circuito hacia los vértices
            val chipHalf = r * 0.44f
            val pinLen = r * 0.14f
            val lineAlpha = 0.45f
            drawLine(
                color = onBadge.copy(alpha = lineAlpha),
                start = Offset(cx, cy - r),
                end = Offset(cx, cy - chipHalf),
                strokeWidth = strokeWidth * 0.7f
            )
            drawLine(
                color = onBadge.copy(alpha = lineAlpha),
                start = Offset(cx - r * 0.866f, cy + r * 0.5f),
                end = Offset(cx - chipHalf, cy + chipHalf * 0.45f),
                strokeWidth = strokeWidth * 0.7f
            )
            drawLine(
                color = onBadge.copy(alpha = lineAlpha),
                start = Offset(cx + r * 0.866f, cy + r * 0.5f),
                end = Offset(cx + chipHalf, cy + chipHalf * 0.45f),
                strokeWidth = strokeWidth * 0.7f
            )

            // Cuerpo del microchip central
            val chipTopLeft = Offset(cx - chipHalf, cy - chipHalf)
            val chipSize = Size(chipHalf * 2f, chipHalf * 2f)
            drawRoundRect(
                color = primary.copy(alpha = 0.85f),
                topLeft = chipTopLeft,
                size = chipSize,
                cornerRadius = CornerRadius(chipHalf * 0.22f)
            )
            drawRoundRect(
                color = onBadge,
                topLeft = chipTopLeft,
                size = chipSize,
                cornerRadius = CornerRadius(chipHalf * 0.22f),
                style = Stroke(width = strokeWidth * 0.85f)
            )

            // Pines superiores e inferiores del chip
            for (offsetFactor in listOf(-0.45f, 0f, 0.45f)) {
                val px = cx + chipHalf * offsetFactor
                drawLine(
                    color = onBadge.copy(alpha = 0.85f),
                    start = Offset(px, cy - chipHalf - pinLen),
                    end = Offset(px, cy - chipHalf),
                    strokeWidth = strokeWidth * 0.65f,
                    cap = StrokeCap.Round
                )
                drawLine(
                    color = onBadge.copy(alpha = 0.85f),
                    start = Offset(px, cy + chipHalf),
                    end = Offset(px, cy + chipHalf + pinLen),
                    strokeWidth = strokeWidth * 0.65f,
                    cap = StrokeCap.Round
                )
            }
        }

        Text(
            text = "SPE",
            color = onBadge,
            fontWeight = FontWeight.ExtraBold,
            fontSize = (size.value * 0.19f).coerceAtLeast(8f).sp,
            letterSpacing = 0.5.sp
        )
    }
}
