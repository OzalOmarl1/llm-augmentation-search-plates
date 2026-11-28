# Ç4 açılış zinciri (Ek F §11.3): onay mühürü → HARİCİ bellek sınaması → HARİCİ açılışı (tek sefer) → mühür doğrulama
# → CCPD2019/2020 test betimsel (kuru → aç → mühür doğrulama). Her adım öncekinin rc=0'ına bağlı; hata olursa durur.
# Sonuç değeri BASILMAZ (betikler basmaz). Kullanım: powershell -NoProfile -ExecutionPolicy Bypass -File kuyruk\BASLAT-c4-acilis.ps1
$ws = Split-Path -Parent $PSScriptRoot
$py = "$ws\env\.venv\Scripts\python.exe"
$log = "$ws\runs\kuyruklar\c4-acilis.log"
$env:PYTHONIOENCODING = "utf-8"
Set-Location $ws
function Yaz($s) { "[$(Get-Date -Format s)] $s" | Out-File -Append -Encoding utf8 $log }
function Adim($ad, [string[]]$argv) {
    Yaz "BASLA $ad :: $($argv -join ' ')"
    $q = @("-I") + ($argv | ForEach-Object { "`"$_`"" })
    $p = Start-Process -FilePath $py -ArgumentList $q -WorkingDirectory $ws -Wait -PassThru -WindowStyle Hidden `
        -RedirectStandardOutput "$ws\runs\kuyruklar\c4-acilis.$ad.stdout.log" `
        -RedirectStandardError "$ws\runs\kuyruklar\c4-acilis.$ad.stderr.log"
    $rc = $p.ExitCode
    Yaz "BITTI $ad rc=$rc"
    if ($rc -ne 0) { Yaz "ZINCIR-DURDU $ad rc=$rc"; exit $rc }
}
Yaz "ZINCIR-BASLADI pid=$PID"
while (-not (Test-Path "$ws\sonuclar\onay\c4\MUHUR.json")) {
    if (-not (Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'onay_degerlendir\.py' })) {
        Yaz "ZINCIR-DURDU onay süreci yok ve mühür yok"; exit 3
    }
    Start-Sleep 30
}
Start-Sleep 10
Adim "onay-muhur" @("scripts\onay_degerlendir.py", "muhur-dogrula", "--etap", "c4")
Adim "harici-bellek" @("scripts\harici_degerlendir.py", "bellek-sinama")
$b = (Get-Content "$ws\sonuclar\c4-harici-bellek-sinama.json" -Raw -Encoding utf8 | ConvertFrom-Json).onerilen_batch_1920
if ($null -eq $b) { Yaz "ZINCIR-DURDU 1920'de sığan batch yok"; exit 4 }
Yaz "batch_1920=$b"
Adim "harici-ac" @("scripts\harici_degerlendir.py", "degerlendir", "--ac", "--batch-1920", "$b")
Adim "harici-muhur" @("scripts\harici_degerlendir.py", "muhur-dogrula")
Adim "test-kuru" @("scripts\c4_test_degerlendir.py", "kuru")
Adim "test-ac" @("scripts\c4_test_degerlendir.py", "degerlendir", "--c4-test-ac")
Adim "test-muhur" @("scripts\c4_test_degerlendir.py", "muhur-dogrula")
Yaz "ZINCIR-TAMAM"
