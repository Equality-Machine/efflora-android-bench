#!/bin/bash
# Puts a throwaway Jetpack Compose setup over the start in /workspace/testbed (the Kotlin Compose compiler plugin on the
# root build script's classpath, the plugin and the Compose libraries in :presentation, one composable), so that one
# build caches the Compose toolchain the task names for offline use. warmup.sh builds with it and then restores the
# start (git checkout + git clean): the start's sources never keep any of it.
set -euo pipefail
cd /workspace/testbed
python3 - <<'PY'
from pathlib import Path
root = Path('build.gradle')
text = root.read_text()
anchor = 'classpath "org.jetbrains.kotlin:kotlin-gradle-plugin:$kotlin_version"'
assert anchor in text
root.write_text(text.replace(anchor, anchor + '\n\t\tclasspath "org.jetbrains.kotlin:compose-compiler-gradle-plugin:$kotlin_version"', 1))
app = Path('presentation/build.gradle')
text = app.read_text()
anchor = "apply plugin: 'kotlin-parcelize'"
assert anchor in text
text = text.replace(anchor, anchor + "\napply plugin: 'org.jetbrains.kotlin.plugin.compose'", 1)
anchor = '\t\tviewBinding true'
assert anchor in text
text = text.replace(anchor, '\t\tcompose true\n' + anchor, 1)
text += '''
dependencies {
	implementation platform('androidx.compose:compose-bom:2026.09.00')
	implementation 'androidx.compose.runtime:runtime'
	implementation 'androidx.compose.runtime:runtime-saveable'
	implementation 'androidx.compose.ui:ui'
	implementation 'androidx.compose.ui:ui-graphics'
	implementation 'androidx.compose.ui:ui-text'
	implementation 'androidx.compose.ui:ui-unit'
	implementation 'androidx.compose.ui:ui-tooling-preview'
	implementation 'androidx.compose.foundation:foundation'
	implementation 'androidx.compose.foundation:foundation-layout'
	implementation 'androidx.compose.animation:animation'
	implementation 'androidx.compose.material3:material3'
	implementation 'androidx.compose.material:material-icons-core'
	implementation 'androidx.compose.material:material-icons-extended'
	implementation 'androidx.activity:activity-compose:1.8.2'
	implementation 'androidx.lifecycle:lifecycle-runtime-compose:2.11.0'
	implementation 'androidx.lifecycle:lifecycle-viewmodel-compose:2.11.0'
	implementation 'androidx.fragment:fragment-compose:1.9.1'
	debugImplementation 'androidx.compose.ui:ui-tooling'
}
'''
app.write_text(text)
src = Path('presentation/src/main/java/bench/warmup/WarmupCompose.kt')
src.parent.mkdir(parents=True, exist_ok=True)
src.write_text('''package bench.warmup

import android.content.Context
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.clickable
import androidx.compose.foundation.combinedClickable
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.MoreVert
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.ComposeView
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import kotlinx.coroutines.flow.MutableStateFlow

@OptIn(ExperimentalMaterial3Api::class, ExperimentalFoundationApi::class)
@Composable
fun WarmupScreen(names: List<String>) {
\tval flow = MutableStateFlow(names)
\tval shown by flow.collectAsStateWithLifecycle()
\tvar open by rememberSaveable { mutableStateOf(false) }
\tMaterialTheme {
\t\tScaffold(topBar = { TopAppBar(title = { Text("WARMUP") }, actions = { Icon(Icons.Filled.MoreVert, "More options") }) }) { padding ->
\t\t\tLazyColumn(Modifier.padding(padding)) {
\t\t\t\titems(shown, key = { it }) { name ->
\t\t\t\t\tColumn(Modifier.combinedClickable(onLongClick = {}, onClick = { open = true }).padding(16.dp).semantics { contentDescription = name }) { Text(name) }
\t\t\t\t}
\t\t\t}
\t\t\tif (open) {
\t\t\t\tModalBottomSheet(onDismissRequest = { open = false }) { Text("sheet", Modifier.clickable { open = false }) }
\t\t\t\tAlertDialog(onDismissRequest = { open = false }, confirmButton = { TextButton(onClick = { open = false }) { Text("OK") } }, text = { Text("dialog") })
\t\t\t}
\t\t}
\t}
}

@Preview
@Composable
fun WarmupPreview() = WarmupScreen(listOf("a", "b"))

fun warmupView(context: Context) = ComposeView(context).apply { setContent { WarmupScreen(listOf("a")) } }
''')
PY
echo "compose overlay applied"
