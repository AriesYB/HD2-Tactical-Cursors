param([switch]$Quiet, [switch]$ExtraHiDPI)

$ErrorActionPreference = 'Stop'
$schemeName = 'HD2 Tactical Cursors'
$legacyName = "$schemeName - Extra HiDPI"
$roles = 'Arrow', 'Help', 'AppStarting', 'Wait', 'Crosshair', 'IBeam',
    'NWPen', 'No', 'SizeNS', 'SizeWE', 'SizeNWSE', 'SizeNESW', 'SizeAll',
    'UpArrow', 'Hand', 'Pin', 'Person'
$source = Join-Path $PSScriptRoot 'Cursors'
$destination = Join-Path $env:LOCALAPPDATA $schemeName
if ($destination.Contains(',')) {
    throw 'The Windows cursor scheme format does not support commas in cursor paths.'
}

$names = foreach ($role in $roles) {
    $extension = if ($role -in 'AppStarting', 'Wait') { 'ani' } else { 'cur' }
    "$role.$extension"
}

foreach ($directory in $source, (Join-Path $source 'ExtraHiDPI')) {
    foreach ($name in $names) {
        $path = Join-Path $directory $name
        if (!(Test-Path -LiteralPath $path -PathType Leaf)) {
            throw "Missing cursor file: $path. Extract the entire ZIP before running the installer."
        }
    }
}

function Copy-CursorSet($from, $to) {
    [System.IO.Directory]::CreateDirectory($to) | Out-Null
    foreach ($name in $names) {
        $path = Join-Path $to $name
        Copy-Item -LiteralPath (Join-Path $from $name) -Destination $path -Force
        $path
    }
}

$cursorPaths = Copy-CursorSet $source $destination
$extraPaths = Copy-CursorSet (Join-Path $source 'ExtraHiDPI') (Join-Path $destination 'ExtraHiDPI')
$settings = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey('Control Panel\Cursors')
$schemes = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey('Control Panel\Cursors\Schemes')
try {
    Add-Type -Name CursorRefresh -Namespace HD2 -MemberDefinition @'
[System.Runtime.InteropServices.DllImport("user32.dll")]
public static extern bool SetProcessDPIAware();
[System.Runtime.InteropServices.DllImport("user32.dll")]
public static extern uint GetDpiForSystem();
[System.Runtime.InteropServices.DllImport("user32.dll", SetLastError = true)]
public static extern bool SystemParametersInfo(uint action, uint parameter, System.IntPtr value, uint flags);
'@
    [void][HD2.CursorRefresh]::SetProcessDPIAware()
    $baseSize = $settings.GetValue('CursorBaseSize', 32)
    if ($ExtraHiDPI -or ($baseSize * [HD2.CursorRefresh]::GetDpiForSystem() -gt 256 * 96)) {
        $cursorPaths = $extraPaths
    }

    $schemes.SetValue($schemeName, ($cursorPaths -join ','))
    $active = $settings.GetValue('')
    if ($active -in $schemeName, $legacyName) {
        for ($index = 0; $index -lt $roles.Count; $index++) {
            $settings.SetValue($roles[$index], $cursorPaths[$index])
        }
        $settings.SetValue('', $schemeName)
        if (![HD2.CursorRefresh]::SystemParametersInfo(0x57, 0, [IntPtr]::Zero, 0)) {
            Write-Warning 'To reload the updated cursors, reselect the scheme in Mouse Properties and click Apply.'
        }
    }
    $schemes.DeleteValue($legacyName, $false)
} finally {
    $schemes.Dispose()
    $settings.Dispose()
}

if (!$Quiet) {
    Start-Process -FilePath 'control.exe' -ArgumentList 'main.cpl' -WindowStyle Normal
}
