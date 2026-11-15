# Builds the Android APK (debug-signed, for testing on your own phone).
#   powershell -ExecutionPolicy Bypass -File tools\build_android.ps1
# Needs (installed in milestone 12): JDK 17 at A:\Tools\jdk17, Android SDK at
# A:\Tools\android-sdk, Godot 4.7.2 export templates. Godot's editor settings point at
# the JDK and SDK; the debug keystore is in %APPDATA%\Godot\keystores.
# Output: build\IdleRealm.apk
$ErrorActionPreference = 'Continue'
$godot = 'C:\Godot\Godot_v4.7.2-stable_win64_console.exe'
$project = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$env:JAVA_HOME = 'A:\Tools\jdk17'
New-Item -ItemType Directory -Force (Join-Path $project 'build') | Out-Null
& $godot --headless --path $project --import 2>&1 | Out-Null
$out = & $godot --headless --path $project --export-debug 'Android' 'build/IdleRealm.apk' 2>&1 | ForEach-Object { "$_" }
$errors = $out | Where-Object { $_ -match '^ERROR|SCRIPT ERROR|Parse Error' }
$apk = Join-Path $project 'build\IdleRealm.apk'
if ($errors -or -not (Test-Path $apk)) {
    $errors | ForEach-Object { Write-Host $_ -ForegroundColor Red }
    Write-Host 'ANDROID BUILD FAILED' -ForegroundColor Red
    exit 1
}
& 'A:\Tools\android-sdk\build-tools\35.0.1\apksigner.bat' verify $apk
if ($LASTEXITCODE -ne 0) { Write-Host 'APK signature check failed' -ForegroundColor Red; exit 1 }
Write-Host ("Built {0} ({1:N1} MB)" -f $apk, ((Get-Item $apk).Length / 1MB)) -ForegroundColor Green

# Also a release-mode build (smaller and faster, no debugger), signed with the same test
# key so it installs over the debug one: build\IdleRealm-test.apk. A real release key comes
# later, before sharing publicly.
$env:GODOT_ANDROID_KEYSTORE_RELEASE_PATH = "$env:APPDATA\Godot\keystores\debug.keystore"
$env:GODOT_ANDROID_KEYSTORE_RELEASE_USER = 'androiddebugkey'
$env:GODOT_ANDROID_KEYSTORE_RELEASE_PASSWORD = 'android'
$test = Join-Path $project 'build\IdleRealm-test.apk'
& $godot --headless --path $project --export-release 'Android' 'build/IdleRealm-test.apk' 2>&1 | Out-Null
if (Test-Path $test) {
    Write-Host ("Built {0} ({1:N1} MB)" -f $test, ((Get-Item $test).Length / 1MB)) -ForegroundColor Green
}
exit 0
