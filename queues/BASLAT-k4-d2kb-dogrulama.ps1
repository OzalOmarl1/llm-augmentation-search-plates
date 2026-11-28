# k4-d2kb-dogrulama'yı harness dışında ayrık süreç olarak başlatır (şef ya da kullanıcı). Bir kez çalıştırın.
$ws = Split-Path -Parent $PSScriptRoot
$py = "$ws\env\.venv\Scripts\python.exe"
$kq = (Resolve-Path "$ws\..\..\.claude\skills\konudan-makale\scripts\kuyruk.py").Path
if (Test-Path "$ws\runs\kuyruklar\k4-d2kb-dogrulama.baslat.json") { Write-Host "k4-d2kb-dogrulama zaten başlatılmış."; exit 1 }
$env:PYTHONIOENCODING = "utf-8"
$p = Start-Process -FilePath $py -ArgumentList @("`"$kq`"", "--kok", "`"$ws`"", "kos", "k4-d2kb-dogrulama", "--kademeli") -WorkingDirectory $ws -RedirectStandardOutput "$ws\runs\kuyruklar\k4-d2kb-dogrulama.stdout.log" -RedirectStandardError "$ws\runs\kuyruklar\k4-d2kb-dogrulama.stderr.log" -WindowStyle Hidden -PassThru
Write-Host "k4-d2kb-dogrulama başladı pid=$($p.Id)"

