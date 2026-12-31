@echo off
start "ScreenShare signaling server" cmd /k "python server.py"
timeout /t 2 >nul
start "ScreenShare Streamlit" cmd /k "streamlit run app.py"
