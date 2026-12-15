package pe.factory.mobile

import android.content.Context
import androidx.room.*
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import java.io.IOException
import java.util.concurrent.TimeUnit

@Entity
data class Snapshot(@PrimaryKey val id: Int = 1, val body: String, val saved: Long)

@Dao
interface Snapshots {
    @Query("SELECT * FROM Snapshot WHERE id = 1")
    fun read(): Snapshot?
    @Insert(onConflict = OnConflictStrategy.REPLACE)
    fun save(row: Snapshot)
}

@Database(entities = [Snapshot::class], version = 1, exportSchema = false)
abstract class LocalDb : RoomDatabase() {
    abstract fun snapshots(): Snapshots
    companion object {
        fun open(context: Context) = Room.databaseBuilder(context, LocalDb::class.java, "cache").build()
    }
}

class Rejected(message: String) : IOException(message)

object Api {
    internal var debugBase = "http://127.0.0.1:8080"
    private val client = OkHttpClient.Builder().callTimeout(7, TimeUnit.SECONDS)
        .followRedirects(false).retryOnConnectionFailure(false).build()

    private fun call(url: String, data: JSONObject? = null): JSONObject {
        val request = Request.Builder().url(url)
        if (data != null) request.post(data.toString().toRequestBody("application/json".toMediaType()))
        client.newCall(request.build()).execute().use { response ->
            val json = JSONObject(response.body!!.string())
            if (response.code == 409 || response.code == 422)
                throw Rejected(if (response.code == 409) json.getString("detail") else "Revisa los datos")
            if (!response.isSuccessful) throw IOException()
            return json
        }
    }

    fun sync(action: String?, data: JSONObject?): Snapshot {
        val base = if (BuildConfig.DEBUG) debugBase else {
            val route = call(BuildConfig.DIRECTORY + "/apps/" + BuildConfig.APP)
            check(route.getString("app") == BuildConfig.APP)
            route.getString("url").also { check(validServer(it)) }
        }
        val health = call("$base/health")
        check(health.getString("app") == BuildConfig.APP && health.getInt("api") == 1 &&
            health.getString("status") == "ok")
        val result = if (action == null) call("$base/api/state")
                     else call("$base/api/$action", requireNotNull(data))
        validateSnapshot(result)
        return Snapshot(body = result.toString(), saved = System.currentTimeMillis())
    }
}
