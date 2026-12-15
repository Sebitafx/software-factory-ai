package pe.factory.mobile

import android.app.Application
import android.os.Bundle
import android.text.format.DateFormat
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.viewModels
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.lifecycleScope
import androidx.lifecycle.repeatOnLifecycle
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.*
import org.json.JSONObject

class Store(app: Application) : AndroidViewModel(app) {
    private val db = LocalDb.open(app)
    var snapshot by mutableStateOf<Snapshot?>(null)
        private set
    var online by mutableStateOf(false)
        private set
    var busy by mutableStateOf(false)
        private set
    var error by mutableStateOf("")
        private set

    fun sync(action: String? = null, data: JSONObject? = null, done: () -> Unit = {}) {
        if (busy || (action != null && !online)) return
        busy = true
        if (action != null) error = ""
        viewModelScope.launch {
            try {
                if (snapshot == null) snapshot = withContext(Dispatchers.IO) { db.snapshots().read() }
                snapshot = withContext(Dispatchers.IO) {
                    Api.sync(action, data).also { db.snapshots().save(it) }
                }
                online = true
                done()
            } catch (e: Rejected) {
                error = e.message.orEmpty()
            } catch (e: CancellationException) {
                throw e
            } catch (_: Exception) {
                online = false
                if (action != null) error = "Resultado incierto. Actualiza antes de repetir."
            } finally {
                busy = false
            }
        }
    }
}

class MainActivity : ComponentActivity() {
    private val model: Store by viewModels()
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        lifecycleScope.launch {
            repeatOnLifecycle(Lifecycle.State.RESUMED) {
                while (isActive) {
                    model.sync()
                    delay(30000)
                }
            }
        }
        setContent {
            MaterialTheme(colorScheme = lightColorScheme(primary = Color(0xFF215348),
                secondaryContainer = Color(0xFFD9EDE2), background = Color(0xFFFAF8F1))) {
                Surface(Modifier.fillMaxSize(), color = MaterialTheme.colorScheme.background) {
                    Column(Modifier.safeDrawingPadding().padding(16.dp)) {
                        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                            Text("__TITLE__", style = MaterialTheme.typography.headlineMedium)
                            TextButton(onClick = { model.sync() }, enabled = !model.busy) { Text("Actualizar") }
                        }
                        val row = model.snapshot
                        Text(when {
                            model.online -> "En línea"
                            model.busy -> "Conectando…"
                            row == null -> "Sin conexión · Sin datos guardados"
                            else -> "Sin conexión · Solo lectura"
                        }, color = MaterialTheme.colorScheme.primary)
                        if (row != null) Text("Actualizado " + DateFormat.format("dd/MM HH:mm", row.saved),
                            style = MaterialTheme.typography.bodySmall)
                        if (model.error.isNotEmpty()) Text(model.error, color = MaterialTheme.colorScheme.error)
                        if (row != null) AppScreen(JSONObject(row.body), model)
                    }
                }
            }
        }
    }
}
