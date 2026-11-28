# Ç4: verilen kuyruğu harness dışında ayrık süreç olarak başlatır (BASLAT-k4-tur5b.ps1 deseninin genel hâli).
# Kullanım: powershell -NoProfile -ExecutionPolicy Bypass -File kuyruk\BASLAT-kuyruk.ps1 -Ad c4-duman
param([Parameter(Mandatory = $true)][string]$Ad)
$ws = Split-Path -Parent $PSScriptRoot
$py = "$ws\env\.venv\Scripts\python.exe"
$kq = (Resolve-Path "$ws\..\..\.claude\skills\konudan-makale\scripts\kuyruk.py").Path
if (Test-Path "$ws\runs\kuyruklar\$Ad.baslat.json") { Write-Host "$Ad zaten başlatılmış."; exit 1 }
if (-not (Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'termal_bekci\.py' })) { Write-Host "TERMAL BEKÇİ ÇALIŞMIYOR — kuyruk başlatılmadı."; exit 2 }
$env:PYTHONIOENCODING = "utf-8"
$p = Start-Process -FilePath $py -ArgumentList @("`"$kq`"", "--kok", "`"$ws`"", "kos", $Ad, "--kademeli") -WorkingDirectory $ws -RedirectStandardOutput "$ws\runs\kuyruklar\$Ad.stdout.log" -RedirectStandardError "$ws\runs\kuyruklar\$Ad.stderr.log" -WindowStyle Hidden -PassThru
Write-Host "$Ad başladı pid=$($p.Id)"
