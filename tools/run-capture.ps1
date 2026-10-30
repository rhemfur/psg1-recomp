# Runs the port for a while, captures only its window at the given times, then stops it.
param(
    [int[]]$Times = @(5, 15, 30),
    [string]$Tag = "run"
)

$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
$env:PATH = "C:\msys64\clang64\bin;$env:PATH"

Add-Type -AssemblyName System.Drawing
Add-Type @'
using System; using System.Runtime.InteropServices;
public class PsgWin {
    [StructLayout(LayoutKind.Sequential)] public struct R { public int L, T, Ri, B; }
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out R r);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint f);
}
'@

New-Item -ItemType Directory -Force "$root\shots" | Out-Null
$p = Start-Process -FilePath "$root\out\psg1.exe" -ArgumentList "game\SLPM_623.62" `
    -RedirectStandardOutput "$root\run.log" -RedirectStandardError "$root\run.err" -PassThru

$prev = 0
foreach ($t in $Times) {
    Start-Sleep ($t - $prev); $prev = $t
    $p.Refresh()
    if ($p.HasExited) { "exited with $($p.ExitCode) before t=$t"; break }
    $h = $p.MainWindowHandle
    $r = New-Object PsgWin+R
    [PsgWin]::GetClientRect($h, [ref]$r) | Out-Null
    $bmp = New-Object Drawing.Bitmap $r.Ri, $r.B
    $g = [Drawing.Graphics]::FromImage($bmp)
    $dc = $g.GetHdc()
    # PW_CLIENTONLY | PW_RENDERFULLCONTENT
    [PsgWin]::PrintWindow($h, $dc, 3) | Out-Null
    $g.ReleaseHdc($dc)
    $file = "$root\shots\$Tag-$t.png"
    $bmp.Save($file)
    $colors = @{}
    for ($x = 0; $x -lt $bmp.Width; $x += 8) { for ($y = 0; $y -lt $bmp.Height; $y += 8) { $colors[$bmp.GetPixel($x, $y).ToArgb()] = 1 } }
    "t=$t $file colors=$($colors.Count)"
    $bmp.Dispose()
}
if (-not $p.HasExited) { Stop-Process $p -Force }
