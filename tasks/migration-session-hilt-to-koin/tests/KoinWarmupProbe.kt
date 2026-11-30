// Compiled once while the image is built so that the Koin libraries the statement allows are in the offline cache with
// their transforms; removed again before the image is finished (the start never contains it).
package bench.warmup

import android.app.Application
import android.content.Context
import androidx.compose.runtime.Composable
import androidx.lifecycle.ViewModel
import androidx.work.CoroutineWorker
import androidx.work.WorkerParameters
import org.koin.android.ext.koin.androidContext
import org.koin.androidx.compose.koinViewModel
import org.koin.androidx.workmanager.dsl.worker
import org.koin.androidx.workmanager.koin.workManagerFactory
import org.koin.core.context.startKoin
import org.koin.core.module.dsl.viewModel
import org.koin.core.parameter.parametersOf
import org.koin.core.qualifier.named
import org.koin.dsl.bind
import org.koin.dsl.module
import org.koin.java.KoinJavaComponent

interface ProbeApi
class ProbeImpl : ProbeApi
class ProbeViewModel(val id: String) : ViewModel()
class ProbeWorker(context: Context, params: WorkerParameters, val api: ProbeApi) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result = Result.success()
}

val probeModule = module {
    single { ProbeImpl() } bind ProbeApi::class
    single(named("probe")) { "probe" }
    viewModel { (id: String) -> ProbeViewModel(id) }
    worker { ProbeWorker(get(), get(), get()) }
}

fun startProbe(app: Application) {
    startKoin {
        androidContext(app)
        workManagerFactory()
        modules(probeModule)
    }
    KoinJavaComponent.get<ProbeApi>(ProbeApi::class.java)
}

@Composable
fun ProbeScreen(id: String) {
    koinViewModel<ProbeViewModel> { parametersOf(id) }
}
