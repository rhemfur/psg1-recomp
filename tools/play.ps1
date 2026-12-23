# Drives the port with synthetic key presses and saves raylib screenshots (F12) along the way.
# Steps: "wait:<seconds>", "key:<name>:<ms>", "shot:<name>", "trigger:<file>" (creates an empty file),
# "repeat:<count>:<key>:<ms>:<gapMs>:<shotEvery>:<prefix>"
param(
    [string[]]$Steps = @(
        "wait:28", "key:enter:1000", "wait:13", "key:c:500", "wait:15",
        "repeat:60:c:300:1500:10:play"
    ),
    # Leave the game running at the end, and drive that running game in a later call.
    [switch]$Keep,
    [switch]$Attach
)

$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
$env:PATH = "C:\msys64\clang64\bin;$env:PATH"

Add-Type @'
using System; using System.Runtime.InteropServices;
public class PsgKeys { [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l); }
'@

# Virtual key and scan code per runtime pad mapping (Enter=Start, Z/X/C/V=Square/Cross/Circle/Triangle).
$keys = @{
    enter = @(0x0D, 0x1C); z = @(0x5A, 0x2C); x = @(0x58, 0x2D); c = @(0x43, 0x2E); v = @(0x56, 0x2F)
    up = @(0x26, 0x48); down = @(0x28, 0x50); left = @(0x25, 0x4B); right = @(0x27, 0x4D)
    rshift = @(0xA1, 0x36); f12 = @(0x7B, 0x58)
}

function Send-Key([IntPtr]$h, [string]$name, [int]$ms) {
    $vk, $sc = $keys[$name]
    $ext = if ($name -in 'up', 'down', 'left', 'right') { 1 -shl 24 } else { 0 }
    [PsgKeys]::PostMessage($h, 0x100, [IntPtr]$vk, [IntPtr](1 -bor ($sc -shl 16) -bor $ext)) | Out-Null
    Start-Sleep -Milliseconds $ms
    [PsgKeys]::PostMessage($h, 0x101, [IntPtr]$vk, [IntPtr]([int64](0xC0000001 -bor ($sc -shl 16) -bor $ext))) | Out-Null
}

function Save-Shot([IntPtr]$h, [string]$name) {
    Send-Key $h f12 80
    Start-Sleep -Milliseconds 700
    Get-ChildItem "$root\screenshot*.png" -ErrorAction SilentlyContinue |
        ForEach-Object { Move-Item $_.FullName "$root\shots\$name.png" -Force }
}

New-Item -ItemType Directory -Force "$root\shots" | Out-Null
Get-ChildItem "$root\screenshot*.png" -ErrorAction SilentlyContinue | Remove-Item
if ($Attach) {
    $p = Get-Process psg1 | Select-Object -First 1
} else {
    $p = Start-Process -FilePath "$root\out\psg1.exe" -ArgumentList "game\SLPM_623.62" `
        -RedirectStandardOutput "$root\run.log" -RedirectStandardError "$root\run.err" -PassThru
}
$h = [IntPtr]::Zero

foreach ($step in $Steps) {
    $parts = $step.Split(':')
    $p.Refresh()
    if ($p.HasExited) { "exited with $($p.ExitCode) at step $step"; break }
    if ($h -eq [IntPtr]::Zero) { $h = $p.MainWindowHandle }
    switch ($parts[0]) {
        'wait' { Start-Sleep -Seconds ([double]$parts[1]) }
        'key' { $h = $p.MainWindowHandle; Send-Key $h $parts[1] ([int]$parts[2]) }
        'shot' { $h = $p.MainWindowHandle; Save-Shot $h $parts[1] }
        'trigger' { New-Item -ItemType File "$root\$($parts[1])" -Force | Out-Null }
        'repeat' {
            $count, $key, $ms, $gap, $every, $prefix = $parts[1..6]
            for ($i = 1; $i -le [int]$count; $i++) {
                $p.Refresh(); if ($p.HasExited) { "exited with $($p.ExitCode) at press $i"; break }
                $h = $p.MainWindowHandle
                Send-Key $h $key ([int]$ms)
                Start-Sleep -Milliseconds ([int]$gap)
                if ($i % [int]$every -eq 0) { Save-Shot $h ("{0}-{1:D3}" -f $prefix, $i) }
            }
        }
    }
}

$p.Refresh()
if ($p.HasExited) { "game is not running" }
elseif ($Keep) { "kept running" }
else { Stop-Process $p -Force; "stopped (still running)" }
