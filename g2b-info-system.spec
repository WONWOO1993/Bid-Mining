# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['src\\g2b_info_system\\app.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('src\\g2b_info_system\\assets\\3DLabs_logo.png', 'assets'),
        ('src\\g2b_info_system\\assets\\app_icon.png', 'assets'),
        ('src\\g2b_info_system\\assets\\app_icon.ico', 'assets'),
        ('src\\g2b_info_system\\assets\\icons\\*.png', 'assets/icons'),
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Bid-Mining',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    icon='src\\g2b_info_system\\assets\\app_icon.ico',
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='Bid-Mining',
)
