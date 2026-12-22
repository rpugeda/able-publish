# BREX XML layout normalizer

Same rules as ABLE’s on-load normalizer: unwrap tags, strip indent / blank lines / trailing invisibles, keep DOCTYPE entities on their own lines, keep elements on their own lines when possible, never emit malformed XML.

## Standalone CLI

Requires **Python 3** (stdlib only).

```powershell
cd _dev\tools\brex-normalize

# In place
.\Normalize-BrexXml.bat path\to\file.xml
.\Normalize-BrexXml.ps1 path\to\a.xml path\to\b.xml

# Dry run
python .\normalize_brex_xml.py --dry-run file.xml

# Write elsewhere
python .\normalize_brex_xml.py -o out.xml in.xml

# Stdin → stdout
Get-Content -Raw in.xml | python .\normalize_brex_xml.py --stdin > out.xml
```

## VS Code / Cursor extension

Folder: [`vscode-extension`](vscode-extension/)

- Command / context menu: **BREX: Normalize XML Layout**
- Optional XML **Format Document** provider
- Pure JavaScript (no Python, no npm runtime deps)

```powershell
cd vscode-extension
npm run package
# then Install from VSIX…
```

Or open the `vscode-extension` folder and press **F5** to run an Extension Development Host.
