@echo off
REM اجرا روی ویندوز: build_exe.bat
python -m pip install -r requirements.txt pyinstaller
if not exist models\fake_news_model.pkl python -m src.train
pyinstaller --noconfirm --onefile --windowed --name FakeNewsDetector --icon assets\app_icon.ico ^
  --add-data "models;models" --add-data "data\external;data\external" --add-data "assets;assets" ^
  --collect-submodules sklearn --hidden-import sklearn.utils._typedefs ^
  --exclude-module streamlit --exclude-module fastapi ^
  desktop_app.py
echo فایل خروجی: dist\FakeNewsDetector.exe
pause
