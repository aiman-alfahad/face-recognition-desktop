# Face Recognition Desktop | التعرف على الوجوه بالكاميرا

[Windows downloads](https://github.com/aiman-alfahad/face-recognition-desktop/releases) · [Browser demo](https://aiman-alfahad.github.io/face-recognition-desktop/)

A local Tkinter application for enrolling consenting participants and matching a single face from a webcam with OpenCV LBPH. The browser demo illustrates texture comparison on two local images. It does not run the desktop recognition pipeline.

## Windows

Download **FaceDesktop.exe** from Releases and run it. The portable application needs no installer, Python installation or MySQL server. The release includes a SHA-256 checksum. The executable is unsigned.

1. Select the camera index (usually 0) and click **Start camera**.
2. Enter a new profile name. Click **Enroll** with one face visible. Turn slightly while the application collects 12 samples.
3. The status displays the closest profile or **Unknown**. Use **Stop** to release the camera.
4. Select a saved name and click **Delete profile** to remove its samples.

## Python 3.11

Use an environment with Tkinter and a working webcam. From the project folder:

```sh
python -m venv .venv
# Activate the environment, then run:
python -m pip install -r requirements.txt
python -m unittest -v
python app.py
```

For the Windows build, install PyInstaller 6.15.0 and run:

```sh
python -m PyInstaller --clean --noconfirm --onefile --windowed --collect-data cv2 --name FaceDesktop app.py
```

## Data and limitations

The app stores names and grayscale face crops in a local, unencrypted SQLite database at `%LOCALAPPDATA%/FaceDesktop/profiles.sqlite3` on Windows. It rebuilds the classifier on startup. The repository contains no personal photos or trained profiles. Start with new enrollments. The original MySQL and dlib prototypes are separate from this implementation.

The detector requires a single frontal face. LBPH uses a provisional distance cutoff of 65. It may misidentify people, especially with changes in lighting or pose. The application has no liveness check and is intended for local experiments, not authentication. Tests cover storage and matching on artificial arrays and GUI startup without camera access.

## التشغيل بالعربي

حمّل ملف **FaceDesktop.exe** من صفحة الإصدارات وشغّله على Windows. اختَر رقم الكاميرا، عادةً 0، واضغط **Start camera**. اكتب اسمًا جديدًا واضغط **Enroll** لتسجيل 12 لقطة بموافقة الشخص. يظهر الاسم الأقرب أو **Unknown** عند عدم وجود تطابق كافٍ. لإيقاف الكاميرا اضغط **Stop**، ولحذف العينات اختَر الاسم واضغط **Delete profile**.

الصور والأسماء محفوظة محليًا في قاعدة بيانات غير مشفّرة. التجربة في المتصفح تقارن ملمس صورتين فقط. التطبيق للتجارب التعليمية ولا يتحقق من حيوية الوجه.
