# PyInstaller spec for Evaluate-cli.exe (Analytic BREX Layer Evaluator (ABLE) command-line tool), Windows, one file.
# Run on the developer's PC with 64-bit Python 3.13 (from the app source folder):
#   py -3.13 -B -m PyInstaller --noconfirm --distpath dist --workpath build packaging_build\Evaluate-cli.spec
import os

ROOT = os.path.abspath(os.path.join(SPECPATH, os.pardir))
ICON = os.path.join(ROOT, "icon", "app.ico")
FONTS = os.path.join(ROOT, "fonts")
FONT_DATAS = []
# The HTML report embeds the four variable Geist faces and Outfit. In a one-file exe they must travel inside the bundle.
for _fn in ("Geist-Variable.ttf", "Geist-Italic-Variable.ttf", "GeistMono-Variable.ttf", "GeistMono-Italic-Variable.ttf", "Outfit-Variable.ttf"):
    _p = os.path.join(FONTS, _fn)
    if not os.path.isfile(_p):
        raise SystemExit(f"missing bundled font file: {_p}")
    FONT_DATAS.append((_p, "fonts"))


a = Analysis(
    [os.path.join(ROOT, "align_brex_cli.py")],
    pathex=[ROOT],
    binaries=[],
    datas=FONT_DATAS + [
        (os.path.join(ROOT, "able", "reports", "template_able.xlsx"), "reports"),
        (os.path.join(ROOT, "able", "reports", "template_able2.xlsx"), "reports"),
    ],
    hiddenimports=[],
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter", "jsonschema", "numpy", "PIL", "pytest"],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="Evaluate-cli",
    debug=False,
    strip=False,
    upx=False,
    console=True,
    icon=ICON if os.path.isfile(ICON) else None,
)
