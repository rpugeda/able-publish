# BREX XML Normalize (VS Code)

Normalizes BREX / XML layout in the editor:

- Unwraps word-wrapped tags and attributes
- Removes indentation and blank lines
- Strips trailing / non-visible characters
- Puts `<!ENTITY>` declarations on their own lines
- Puts elements on their own lines when mixed content allows
- Does **not** write malformed XML (validation before apply)

## Install

### From this folder (development)

1. Open `vscode-extension` in VS Code / Cursor
2. Press **F5** (Run Extension) — or install as a local extension:

```powershell
code --install-extension .\brex-xml-normalize-1.0.0.vsix
```

### Build a VSIX

```powershell
cd _dev\tools\brex-normalize\vscode-extension
npm run package
```

Then **Extensions → … → Install from VSIX…** and pick the generated `.vsix`.

## Use

- **Command Palette:** `BREX: Normalize XML Layout` (active editor)
- **Editor context menu** on an XML file
- **Explorer context menu** on one or more `.xml` / `.brex` files
- **Format Document** when this extension is the XML formatter

## Standalone CLI

See the parent folder: `normalize_brex_xml.py` / `Normalize-BrexXml.bat`.
