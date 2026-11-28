# k4-d2k-p0'yÄ± harness dÄ±ÅŸÄ±nda ayrÄ±k sÃ¼reÃ§ olarak baÅŸlatÄ±r (ÅŸef ya da kullanÄ±cÄ±). Bir kez Ã§alÄ±ÅŸtÄ±rÄ±n.
$ws = Split-Path -Parent $PSScriptRoot
$py = "$ws\env\.venv\Scripts\python.exe"
$kq = (Resolve-Path "$ws\..\..\.claude\skills\konudan-makale\scripts\kuyruk.py").Path
if (Test-Path "$ws\runs\kuyruklar\k4-d2k-p0.baslat.json") { Write-Host "k4-d2k-p0 zaten baÅŸlatÄ±lmÄ±ÅŸ."; exit 1 }
$env:PYTHONIOENCODING = "utf-8"
$p = Start-Process -FilePath $py -ArgumentList @("`"$kq`"", "--kok", "`"$ws`"", "kos", "k4-d2k-p0", "--kademeli") -WorkingDirectory $ws -RedirectStandardOutput "$ws\runs\kuyruklar\k4-d2k-p0.stdout.log" -RedirectStandardError "$ws\runs\kuyruklar\k4-d2k-p0.stderr.log" -WindowStyle Hidden -PassThru
Write-Host "k4-d2k-p0 baÅŸladÄ± pid=$($p.Id)"

