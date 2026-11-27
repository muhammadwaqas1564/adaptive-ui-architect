package com.example.home

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.material3.*
import androidx.compose.material3.adaptive.navigationsuite.NavigationSuiteScaffold
import androidx.compose.runtime.*
import androidx.lifecycle.compose.collectAsStateWithLifecycle

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        enableEdgeToEdge()
        super.onCreate(savedInstanceState)
        setContent { AppTheme { HomeScreen(vm = HomeViewModel()) } }
    }
}

@Composable
fun HomeScreen(vm: HomeViewModel) {
    val user by vm.user.collectAsStateWithLifecycle()
    NavigationSuiteScaffold(navigationSuiteItems = { }) {
        Text("Welcome", style = MaterialTheme.typography.headlineMedium, color = MaterialTheme.colorScheme.onBackground)
        IconButton(onClick = { vm.refresh() }) {
            Icon(Icons.Default.Refresh, contentDescription = "Refresh")
        }
    }
}
