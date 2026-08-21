@echo off
setlocal

pushd "%~dp0" >nul
if errorlevel 1 (
    echo Failed to change to the project directory.
    exit /b 1
)

where python >nul 2>&1
if errorlevel 1 (
    echo Python is required but was not found.
    popd
    exit /b 1
)

python -m PyInstaller --onefile --name "purchase-record-transformer" --distpath dist --workpath build\temp --specpath build main.py
if errorlevel 1 (
    echo Packaging failed. Install PyInstaller separately if it is not available.
    popd
    exit /b 1
)

echo Package created under dist\
popd
