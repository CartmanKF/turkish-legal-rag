$env:PATH = "C:\Users\Administrator\AppData\Local\Programs\Python\Python312;C:\Users\Administrator\AppData\Local\Programs\Python\Python312\Scripts;" + $env:PATH
Set-Location "C:\Users\Administrator\Desktop\nlp"

$logFile = "outputs\overnight_log.txt"
$startTime = Get-Date

"[$startTime] BASLIYOR: 200 soruda ablation calisiyor..." | Tee-Object -FilePath $logFile

python scripts/run_ablation.py --max_questions 200 --save_predictions 2>&1 | Tee-Object -FilePath $logFile -Append

"" | Add-Content $logFile
"[$((Get-Date))] Ablation bitti. Metrikler yeniden hesaplaniyor..." | Tee-Object -FilePath $logFile -Append

python scripts/recompute_metrics.py 2>&1 | Tee-Object -FilePath $logFile -Append

"" | Add-Content $logFile
"[$((Get-Date))] PDF raporu guncelleniyor..." | Tee-Object -FilePath $logFile -Append

python scripts/generate_progress_report.py 2>&1 | Tee-Object -FilePath $logFile -Append

"" | Add-Content $logFile
"[$((Get-Date))] TAMAMLANDI. Sonuclari gormek icin: python show_results.py" | Tee-Object -FilePath $logFile -Append

$endTime = Get-Date
$elapsed = $endTime - $startTime
"Toplam sure: $([math]::Round($elapsed.TotalMinutes, 1)) dakika" | Tee-Object -FilePath $logFile -Append
