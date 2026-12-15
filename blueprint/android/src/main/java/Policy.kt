package pe.factory.mobile

fun validServer(url: String): Boolean {
    if (!url.startsWith("https://")) return false
    val parts = url.removePrefix("https://").split(".")
    return parts.size == 4 && parts.all { it.toIntOrNull()?.let { n -> n in 0..255 && n.toString() == it } == true }
}

fun canEdit(connected: Boolean, busy: Boolean) = connected && !busy
