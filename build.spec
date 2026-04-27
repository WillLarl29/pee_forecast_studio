# -*- mode: python ; coding: utf-8 -*-
# build.spec — Configuración PyInstaller para generar pee_forecast.exe

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=['.'],
    binaries=[],
    datas=[
        ('assets/logo.png',   'assets'),
        ('assets/icon.ico',   'assets'),
        ('assets/theme.json', 'assets'),
        ('data/catalog.xlsx', 'data'),
    ],
    hiddenimports=[
        'sklearn.ensemble._forest',
        'sklearn.ensemble._gb',
        'xgboost',
        'ttkbootstrap',
        'openpyxl',
        'thefuzz',
        'Levenshtein',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='pee_forecast',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,          # Sin ventana de consola
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='assets/icon.ico',
)
