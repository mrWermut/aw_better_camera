param(
    [string]$TargetDevice = "",
    [switch]$DryRun,
    [switch]$Test,
    [switch]$KeepPrimary
)

Add-Type -AssemblyName System.Windows.Forms

Add-Type @"
using System;
using System.Runtime.InteropServices;

public static class DisplayNative {
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Ansi)]
    public struct DEVMODE {
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)] public string dmDeviceName;
        public short dmSpecVersion;
        public short dmDriverVersion;
        public short dmSize;
        public short dmDriverExtra;
        public int dmFields;
        public int dmPositionX;
        public int dmPositionY;
        public int dmDisplayOrientation;
        public int dmDisplayFixedOutput;
        public short dmColor;
        public short dmDuplex;
        public short dmYResolution;
        public short dmTTOption;
        public short dmCollate;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)] public string dmFormName;
        public short dmLogPixels;
        public int dmBitsPerPel;
        public int dmPelsWidth;
        public int dmPelsHeight;
        public int dmDisplayFlags;
        public int dmDisplayFrequency;
        public int dmICMMethod;
        public int dmICMIntent;
        public int dmMediaType;
        public int dmDitherType;
        public int dmReserved1;
        public int dmReserved2;
        public int dmPanningWidth;
        public int dmPanningHeight;
    }

    [DllImport("user32.dll", CharSet = CharSet.Ansi)]
    public static extern bool EnumDisplaySettings(string deviceName, int modeNum, ref DEVMODE devMode);

    [DllImport("user32.dll", CharSet = CharSet.Ansi)]
    public static extern int ChangeDisplaySettingsEx(string deviceName, ref DEVMODE devMode, IntPtr hwnd, uint flags, IntPtr lParam);

    public static bool SetPrimary(string deviceName) {
        DEVMODE mode = new DEVMODE();
        mode.dmSize = (short)Marshal.SizeOf(typeof(DEVMODE));
        if (!EnumDisplaySettings(deviceName, -1, ref mode)) return false;
        const uint CDS_SET_PRIMARY = 0x10;
        const uint CDS_UPDATEREGISTRY = 0x01;
        int result = ChangeDisplaySettingsEx(deviceName, ref mode, IntPtr.Zero, CDS_SET_PRIMARY | CDS_UPDATEREGISTRY, IntPtr.Zero);
        return result == 0;
    }
}
"@

$screens = [System.Windows.Forms.Screen]::AllScreens
$primary = $screens | Where-Object { $_.Primary } | Select-Object -First 1
if (-not $primary) {
    Write-Error "No primary screen found"
    exit 1
}

if ($TargetDevice) {
    $target = $screens | Where-Object { $_.DeviceName -eq $TargetDevice } | Select-Object -First 1
} else {
    $target = $screens |
        Where-Object { -not $_.Primary } |
        Sort-Object { $_.Bounds.Width * $_.Bounds.Height } -Descending |
        Select-Object -First 1
}

if (-not $target) {
    Write-Error "No secondary screen found. Use -TargetDevice '\\.\DISPLAY5'."
    exit 1
}

Write-Host "Primary: $($primary.DeviceName) $($primary.Bounds)"
Write-Host "Target:  $($target.DeviceName) $($target.Bounds)"

if ($DryRun) {
    Write-Host "Dry run: no display changes."
    exit 0
}

if ($Test) {
    if (-not [DisplayNative]::SetPrimary($target.DeviceName)) {
        Write-Error "Failed to set $($target.DeviceName) as primary"
        exit 1
    }
    Start-Sleep -Seconds 2
    if (-not [DisplayNative]::SetPrimary($primary.DeviceName)) {
        Write-Error "Failed to restore $($primary.DeviceName)"
        exit 1
    }
    Write-Host "Display switch test OK; primary restored."
    exit 0
}

if (Get-Process AlanWake -ErrorAction SilentlyContinue) {
    Write-Error "AlanWake.exe is already running. Close it first."
    exit 1
}

$restore = -not $KeepPrimary
try {
    if (-not [DisplayNative]::SetPrimary($target.DeviceName)) {
        Write-Error "Failed to set $($target.DeviceName) as primary"
        exit 1
    }
    Start-Sleep -Seconds 2
    Write-Host "Launching Alan Wake through Steam..."
    Start-Process "steam://rungameid/108710"

    $deadline = (Get-Date).AddMinutes(2)
    while ((Get-Date) -lt $deadline -and -not (Get-Process AlanWake -ErrorAction SilentlyContinue)) {
        Start-Sleep -Milliseconds 500
    }
    if (-not (Get-Process AlanWake -ErrorAction SilentlyContinue)) {
        Write-Error "AlanWake.exe did not start"
        exit 1
    }

    Write-Host "Game started. Waiting for exit..."
    while (Get-Process AlanWake -ErrorAction SilentlyContinue) {
        Start-Sleep -Seconds 2
    }
    Write-Host "Game exited."
} finally {
    if ($restore) {
        Start-Sleep -Seconds 2
        if ([DisplayNative]::SetPrimary($primary.DeviceName)) {
            Write-Host "Primary restored: $($primary.DeviceName)"
        } else {
            Write-Warning "Failed to restore primary: $($primary.DeviceName)"
        }
    }
}
