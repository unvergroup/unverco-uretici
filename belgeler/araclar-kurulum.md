# 🛠️ Araçlar Kurulum Rehberi

Araçlar `C:/Users/hp/Desktop/_tools/` altında kurulu. Yeni bir makineye taşırken:

## 1. Python 3.12+
İndir: https://www.python.org/downloads/
Paketler:
```powershell
pip install pypdf pikepdf jinja2 playwright
python -m playwright install chromium
```

## 2. pdfcpu (ISO 32000 PDF validator)
İndir: https://github.com/pdfcpu/pdfcpu/releases/latest  
Dosya: `pdfcpu_X.XX.X_Windows_x86_64.zip`  
Kur: ZIP'i aç → `pdfcpu.exe` dosyasını `C:/Users/hp/Desktop/_tools/` içine kopyala

Test:
```powershell
"C:/Users/hp/Desktop/_tools/pdfcpu.exe" version
```

## 3. Eclipse Temurin JRE 21 (veraPDF için)
İndir (portable zip):  
`https://api.adoptium.net/v3/binary/latest/21/ga/windows/x64/jre/hotspot/normal/eclipse?project=jdk`

Kur: ZIP'i aç → `C:/Users/hp/Desktop/_tools/jdk-21.0.13.1+2-jre/` olarak dur.

Test:
```powershell
& "C:/Users/hp/Desktop/_tools/jdk-21.0.13.1+2-jre/bin/java.exe" -version
```

## 4. veraPDF 1.30+ (PDF Association resmi denetçisi)
İndir: https://software.verapdf.org/releases/verapdf-installer.zip  
Kur:
1. ZIP'i aç → `verapdf-greenfield-X.XX.X/` klasörü
2. Headless install için `verapdf-autoinstall.xml` dosyası (bu klasörde):
```xml
<?xml version="1.0" encoding="UTF-8" standalone="no"?>
<AutomatedInstallation langpack="eng">
    <com.izforge.izpack.panels.htmlhello.HTMLHelloPanel id="welcome"/>
    <com.izforge.izpack.panels.target.TargetPanel id="install_dir">
        <installpath>C:\Users\hp\Desktop\_tools\verapdf</installpath>
    </com.izforge.izpack.panels.target.TargetPanel>
    <com.izforge.izpack.panels.packs.PacksPanel id="sdk_pack_select">
        <pack index="0" name="veraPDF GUI" selected="true"/>
        <pack index="2" name="veraPDF Validation model" selected="true"/>
    </com.izforge.izpack.panels.packs.PacksPanel>
    <com.izforge.izpack.panels.install.InstallPanel id="install"/>
    <com.izforge.izpack.panels.finish.FinishPanel id="finish"/>
</AutomatedInstallation>
```
3. Kur:
```powershell
& "C:/Users/hp/Desktop/_tools/jdk-21.0.13.1+2-jre/bin/java.exe" -jar "verapdf-greenfield-X.XX.X/verapdf-izpack-installer-X.XX.X.jar" verapdf-autoinstall.xml
```
4. CLI wrapper script oluştur: `C:/Users/hp/Desktop/_tools/verapdf.bat`:
```batch
@echo off
"C:\Users\hp\Desktop\_tools\jdk-21.0.13.1+2-jre\bin\java.exe" -classpath "C:\Users\hp\Desktop\_tools\verapdf\bin\cli-1.30.4.jar" org.verapdf.apps.GreenfieldCliWrapper %*
```

Test:
```powershell
& "C:/Users/hp/Desktop/_tools/verapdf.bat" --help
```

## 5. OmniRoute (YZ Kapısı — opsiyonel ama şiddetle önerilir)
Zaten masaüstünde çalışıyor. Claude Code otomatik bağlanır.
İlk oturum: `C:/Users/hp/Desktop/unver group gpt/YZ_KAPISI_OmniRoute.md` dosyasına bak.
