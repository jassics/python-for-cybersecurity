@echo off
setlocal EnableDelayedExpansion
title Instalare pachete Python
echo ===============================================
echo   Instalare pachete Python din lista
echo ===============================================
echo.

REM --- Verifica daca Python este instalat ---
where python >nul 2>nul
if errorlevel 1 (
    echo [EROARE] Python nu a fost gasit in PATH.
    echo Instaleaza Python 3.8 de pe https://www.python.org si bifeaza "Add Python to PATH".
    pause
    exit /b 1
)

python --version
echo.

REM --- Actualizeaza pip ---
echo Actualizez pip, setuptools si wheel...
python -m pip install --upgrade pip setuptools wheel
echo.

set "ESUATE="
set /a OK=0
set /a ERR=0

REM --- Pachetele (fara pyobjc*, care merg doar pe macOS, si fara pathlib, care e deja in Python 3) ---
for %%P in (
    "aiofiles==0.6.0"
    "asgiref==3.3.1"
    "beautifulsoup4==4.9.3"
    "boto3==1.16.14"
    "botocore==1.19.14"
    "bs4==0.0.1"
    "certifi==2020.11.8"
    "chardet==3.0.4"
    "ci-info==0.2.0"
    "click==7.1.2"
    "colorama==0.4.4"
    "configobj==5.0.6"
    "configparser==5.0.1"
    "decorator==4.4.2"
    "Django==3.1.12"
    "etelemetry==0.2.2"
    "filelock==3.0.12"
    "frontend==0.0.3"
    "future==0.18.2"
    "h11==0.11.0"
    "httplib2==0.19.0"
    "idna==2.10"
    "isodate==0.6.0"
    "itsdangerous==1.1.0"
    "jmespath==0.10.0"
    "jsondiff==1.2.0"
    "lxml==4.6.3"
    "networkx==2.5"
    "nibabel==3.2.1"
    "nipype==1.6.0"
    "nmap==0.0.1"
    "numpy==1.19.4"
    "packaging==20.8"
    "pandas==1.1.5"
    "protobuf==3.14.0"
    "prov==2.0.0"
    "PyAudio==0.2.11"
    "pydot==1.4.1"
    "pydub==0.24.1"
    "PyMuPDF==1.18.6"
    "pyparsing==2.4.7"
    "PyPDF2==1.26.0"
    "python-dateutil==2.8.1"
    "pyttsx3==2.90"
    "pytz==2020.4"
    "pyxnat==1.4"
    "rdflib==5.0.0"
    "requests==2.25.0"
    "s3transfer==0.3.3"
    "scipy==1.5.4"
    "selenium==3.141.0"
    "simplejson==3.17.2"
    "six==1.15.0"
    "soupsieve==2.0.1"
    "SpeechRecognition==3.8.1"
    "sqlparse==0.4.1"
    "starlette==0.14.1"
    "traits==6.1.1"
    "urllib3==1.26.5"
    "uvicorn==0.13.2"
    "validators==0.18.1"
    "whois==0.9.7"
) do (
    echo -----------------------------------------------
    echo Instalez %%~P
    python -m pip install "%%~P"
    if errorlevel 1 (
        set "ESUATE=!ESUATE! %%~P"
        set /a ERR+=1
    ) else (
        set /a OK+=1
    )
)

echo.
echo ===============================================
echo   Gata! Instalate cu succes: %OK%   Esuate: %ERR%
echo ===============================================
if defined ESUATE (
    echo Pachete care nu s-au instalat:
    for %%E in (!ESUATE!) do echo    - %%E
    echo.
    echo Sfat: pentru PyAudio incearca:  python -m pip install pipwin ^&^& pipwin install pyaudio
)
echo.
pause
endlocal
