@echo off
powershell -NoProfile -WindowStyle Hidden -Command "Get-CimInstance Win32_Process | Where-Object { ($_.Name -eq 'pythonw.exe' -and $_.CommandLine -like '*GenZ-Wallboard*') -or ($_.Name -eq 'msedge.exe' -and $_.CommandLine -like '*GenZ-Wallboard*') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"
