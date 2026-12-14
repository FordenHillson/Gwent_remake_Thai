@echo off
py -3 "%~dp0tools\w3strings_cli.py" %*
if %ERRORLEVEL% equ 9009 python "%~dp0tools\w3strings_cli.py" %*
