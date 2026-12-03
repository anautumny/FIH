# Reproducible one-file Windows build. Run tools/build_exe.py on Windows.
from pathlib import Path

root=Path(SPECPATH)
datas=[(str(root/'assets'),'assets'),(str(root/'data'),'data')]
datas.extend((str(root/name),'.') for name in (
    'audio_manifest.json','boss_manifest.json','character_manifest.json','fishing_manifest.json'))
datas.append((str(root/'README.md'),'.'))

a=Analysis([str(root/'main.py')],pathex=[str(root)],binaries=[],datas=datas,
    hiddenimports=[],hookspath=[],hooksconfig={},runtime_hooks=[],excludes=[],
    noarchive=False,optimize=0)
pyz=PYZ(a.pure)
exe=EXE(pyz,a.scripts,a.binaries,a.datas,[],name='FIH',debug=False,
    bootloader_ignore_signals=False,strip=False,upx=False,console=False,
    disable_windowed_traceback=False,icon=str(root/'assets/app/fih.ico'))
