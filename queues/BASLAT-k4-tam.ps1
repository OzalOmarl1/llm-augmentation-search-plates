# k4-tam'yı harness dışında ayrık süreç olarak başlatır (şef ya da kullanıcı). Bir kez çalıştırın.
$ws = Split-Path -Parent $PSScriptRoot
$py = "$ws\env\.venv\Scripts\python.exe"
$kq = (Resolve-Path "$ws\..\..\.claude\skills\konudan-makale\scripts\kuyruk.py").Path
if (Test-Path "$ws\runs\kuyruklar\k4-tam.baslat.json") { Write-Host "k4-tam zaten başlatılmış."; exit 1 }
$env:PYTHONIOENCODING = "utf-8"
$p = Start-Process -FilePath $py -ArgumentList @("`"$kq`"", "--kok", "`"$ws`"", "kos", "k4-tam", "--kademeli") -WorkingDirectory $ws -RedirectStandardOutput "$ws\runs\kuyruklar\k4-tam.stdout.log" -RedirectStandardError "$ws\runs\kuyruklar\k4-tam.stderr.log" -WindowStyle Hidden -PassThru
Write-Host "k4-tam başladı pid=$($p.Id)"
