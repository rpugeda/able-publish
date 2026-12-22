"use strict";

const vscode = require("vscode");
const { normalizeText, NormalizeError } = require("./normalize");

function isXmlEditor(editor) {
  if (!editor) return false;
  const lang = editor.document.languageId;
  if (lang === "xml" || lang === "xsl" || lang === "xslt") return true;
  const name = editor.document.fileName.toLowerCase();
  return name.endsWith(".xml") || name.endsWith(".brex");
}

async function normalizeDocument(document) {
  const original = document.getText();
  let normalized;
  try {
    // Refuse to rewrite already-malformed input: validate via normalizeText's checks
    // after a no-op path — call validate on original by attempting normalize.
    normalized = normalizeText(original);
  } catch (e) {
    const msg = e instanceof NormalizeError || e instanceof Error ? e.message : String(e);
    throw new Error(msg);
  }
  if (normalized === original.replace(/\r\n/g, "\n").replace(/\r/g, "\n").replace(/^\uFEFF/, "")) {
    return false;
  }
  const full = new vscode.Range(
    document.positionAt(0),
    document.positionAt(original.length)
  );
  const edit = new vscode.WorkspaceEdit();
  edit.replace(document.uri, full, normalized);
  const ok = await vscode.workspace.applyEdit(edit);
  if (!ok) throw new Error("Workspace edit was rejected");
  return true;
}

async function normalizeUri(uri) {
  const document = await vscode.workspace.openTextDocument(uri);
  const changed = await normalizeDocument(document);
  if (document.isDirty) {
    await document.save();
  }
  return changed;
}

/**
 * @param {vscode.ExtensionContext} context
 */
function activate(context) {
  context.subscriptions.push(
    vscode.commands.registerCommand("brexNormalize.normalizeFile", async () => {
      const editor = vscode.window.activeTextEditor;
      if (!editor || !isXmlEditor(editor)) {
        vscode.window.showWarningMessage("Open an XML file to normalize.");
        return;
      }
      try {
        const changed = await normalizeDocument(editor.document);
        vscode.window.setStatusBarMessage(
          changed ? "BREX XML layout normalized." : "BREX XML already normalized.",
          3000
        );
      } catch (e) {
        vscode.window.showErrorMessage(`BREX normalize failed: ${e.message || e}`);
      }
    })
  );

  context.subscriptions.push(
    vscode.commands.registerCommand("brexNormalize.normalizeExplorer", async (uri, uris) => {
      const list = (uris && uris.length ? uris : uri ? [uri] : []).filter(Boolean);
      if (!list.length) {
        vscode.window.showWarningMessage("Select one or more XML files.");
        return;
      }
      let changedN = 0;
      let errorN = 0;
      for (const u of list) {
        const name = u.fsPath.toLowerCase();
        if (!name.endsWith(".xml") && !name.endsWith(".brex")) continue;
        try {
          if (await normalizeUri(u)) changedN += 1;
        } catch (e) {
          errorN += 1;
          vscode.window.showErrorMessage(`${u.fsPath}: ${e.message || e}`);
        }
      }
      vscode.window.setStatusBarMessage(
        `BREX normalize: ${changedN} changed, ${errorN} error(s).`,
        4000
      );
    })
  );

  // Optional formatter so Format Document works for XML when this is the default formatter.
  context.subscriptions.push(
    vscode.languages.registerDocumentFormattingEditProvider(
      [{ language: "xml" }, { pattern: "**/*.{xml,XML}" }],
      {
        provideDocumentFormattingEdits(document) {
          try {
            const original = document.getText();
            const normalized = normalizeText(original);
            const canon = original.replace(/\r\n/g, "\n").replace(/\r/g, "\n").replace(/^\uFEFF/, "");
            if (normalized === canon) return [];
            return [
              vscode.TextEdit.replace(
                new vscode.Range(
                  document.positionAt(0),
                  document.positionAt(original.length)
                ),
                normalized
              ),
            ];
          } catch {
            return [];
          }
        },
      }
    )
  );
}

function deactivate() {}

module.exports = { activate, deactivate };
