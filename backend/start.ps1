# Start InfoLoom backend server
$pythonExe = "C:\Users\Yee-Xing\AppData\Local\Programs\Python\Python310\python.exe"
Set-Location $PSScriptRoot
& $pythonExe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
