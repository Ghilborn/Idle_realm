# Draws the text blocks of kit3_roofs_montage.py: powershell -File roof_labels.ps1 <labels.json> <out_dir>
param([string]$Json, [string]$Out)
Add-Type -AssemblyName System.Drawing
$items = Get-Content $Json -Raw | ConvertFrom-Json
foreach ($it in $items) {
  $bmp = New-Object System.Drawing.Bitmap ([int]$it.w), ([int]$it.h)
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
  $g.Clear([System.Drawing.Color]::FromArgb(36, 34, 31))
  $y = 4
  foreach ($ln in $it.lines) {
    $style = [System.Drawing.FontStyle]::Regular
    if ($ln.bold) { $style = [System.Drawing.FontStyle]::Bold }
    $f = New-Object System.Drawing.Font("Segoe UI", [single]$ln.size, $style, [System.Drawing.GraphicsUnit]::Pixel)
    $c = [System.Drawing.ColorTranslator]::FromHtml($ln.color)
    $b = New-Object System.Drawing.SolidBrush $c
    $g.DrawString($ln.text, $f, $b, 6.0, [single]$y)
    $y += [int]($ln.size * 1.3)
  }
  $g.Dispose()
  $bmp.Save((Join-Path $Out ($it.name + ".png")), [System.Drawing.Imaging.ImageFormat]::Png)
  $bmp.Dispose()
}
