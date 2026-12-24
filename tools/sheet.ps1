param([string[]]$Names, [string]$Out = "sheet", [int]$Cols = 3)
$root = Split-Path $PSScriptRoot -Parent
Add-Type -AssemblyName System.Drawing
$rows = [int][Math]::Ceiling($Names.Count / $Cols)
$o = New-Object Drawing.Bitmap ($Cols * 480), ($rows * 336)
$g = [Drawing.Graphics]::FromImage($o)
for ($i = 0; $i -lt $Names.Count; $i++) {
    $b = [Drawing.Image]::FromFile("$root\shots\$($Names[$i]).png")
    $g.DrawImage($b, ($i % $Cols) * 480, [int][Math]::Floor($i / $Cols) * 336, 480, 336)
    $b.Dispose()
}
$g.Dispose(); $o.Save("$root\shots\$Out.png"); $o.Dispose()
