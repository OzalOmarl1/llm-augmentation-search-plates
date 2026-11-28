# K5 test açılışını (Ek D) harness dışında ayrık süreç olarak başlatır. Bir kez çalıştırın (KILIT_K5 ikinci çağrıyı reddeder).
$ws = Split-Path -Parent $PSScriptRoot
$py = "$ws\env\.venv\Scripts\python.exe"
if (Test-Path "$ws\sonuclar\test\KILIT_K5.json") { Write-Host "K5 kilidi zaten var."; exit 1 }
$env:PYTHONIOENCODING = "utf-8"
$p = Start-Process -FilePath $py -ArgumentList @("`"$ws\scripts\k5_test_degerlendir.py`"", "degerlendir", "--k5-test-ac", "--calismalar", "C1,C2,C3", "--dondurma", "C3=sonuclar/k4-d2kb-dondurma.json") -WorkingDirectory $ws -RedirectStandardOutput "$ws\runs\kuyruklar\k5-test.stdout.log" -RedirectStandardError "$ws\runs\kuyruklar\k5-test.stderr.log" -WindowStyle Hidden -PassThru
"{`"pid`": $($p.Id), `"baslangic`": `"$(Get-Date -Format s)`"}" | Out-File -Encoding utf8 "$ws\runs\kuyruklar\k5-test.baslat.json"
Write-Host "k5-test basladi pid=$($p.Id)"
