@echo off
cd /d "%~dp0"
if exist .env (
 echo .env exists and has been preserved.
 exit /b 0
)
powershell.exe -NoProfile -Command "$r=[Security.Cryptography.RandomNumberGenerator]::Create();function New-DeskSecret{$b=New-Object byte[] 36;$r.GetBytes($b);[Convert]::ToBase64String($b)};$path=Join-Path $PWD '.env';$cfg=[IO.File]::ReadAllText((Join-Path $PWD '.env.example')).Replace('DB_PASSWORD=',('DB_PASSWORD='+(New-DeskSecret))).Replace('SECRET_KEY=',('SECRET_KEY='+(New-DeskSecret)));$f=[IO.File]::Open($path,'CreateNew','Write','None');try{$out=[Text.Encoding]::UTF8.GetBytes($cfg);$f.Write($out,0,$out.Length)}finally{$f.Close()}"
