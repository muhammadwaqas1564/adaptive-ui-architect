package com.example.home

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { HomeScreen(vm = HomeViewModel()) }
    }
}

@Composable
fun HomeScreen(vm: HomeViewModel, wide: Boolean = false) {
    val items by vm.items.observeAsState(emptyList())
    val user by vm.user.collectAsState()
    Text("Welcome", fontSize = 22.sp, color = Color(0xFF3366FF))
    IconButton(onClick = { vm.refresh() }) {
        Icon(Icons.Default.Refresh, contentDescription = null)
    }
    Box(Modifier.size(32.dp).clickable { vm.open() })
    if (wide) NavigationRail { } else NavigationBar { }
}
