# 无头浏览器把排版 HTML 导出为 3200×1800 高清 PNG
# 用法: .\export_png.ps1 -HtmlPath <工作.html> -PngPath <输出.png>
param(
  [Parameter(Mandatory = $true)][string]$HtmlPath,
  [Parameter(Mandatory = $true)][string]$PngPath
)

$browsers = @(
  "C:\Program Files\Google\Chrome\Application\chrome.exe",
  "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
  "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
  "C:\Program Files\Microsoft\Edge\Application\msedge.exe"
)

$browser = $browsers | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $browser) {
  Write-Error "未找到 Chrome 或 Edge 浏览器，无法导出截图。"
  exit 1
}

$fileUrl = "file:///" + ($HtmlPath -replace '\\', '/')

& $browser --headless=new --disable-gpu --hide-scrollbars `
  --force-device-scale-factor=1 --window-size=3200,1800 `
  --screenshot="$PngPath" $fileUrl

Start-Sleep -Seconds 2

if (Test-Path $PngPath) {
  Write-Host "已导出: $PngPath"
} else {
  Write-Error "截图未生成，请检查 HTML 路径与浏览器环境。"
  exit 1
}
