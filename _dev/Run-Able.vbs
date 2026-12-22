' ABLE GUI launcher with no console window.
' Prefers _dev\source\align_brex.py via pyw; falls back to packaged Evaluate.exe.
Option Explicit
Dim sh, fso, dev, align, exe, srcBuiltin, exeBuiltin, args, i, cmd
Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
dev = fso.GetParentFolderName(WScript.ScriptFullName)
align = dev & "\source\align_brex.py"
exe = dev & "\packaging\able_v1.0.0\Evaluate.exe"

args = ""
For i = 0 To WScript.Arguments.Count - 1
  args = args & " " & Quote(WScript.Arguments(i))
Next

If fso.FileExists(align) Then
  sh.CurrentDirectory = dev & "\source"
  sh.Environment("PROCESS")("PYTHONDONTWRITEBYTECODE") = "1"
  ' 0 = hidden window (no console); False = do not wait
  sh.Run "pyw -3.13 -B align_brex.py" & args, 0, False
  WScript.Quit 0
End If

If fso.FileExists(exe) Then
  srcBuiltin = dev & "\source\builtin"
  exeBuiltin = dev & "\packaging\able_v1.0.0\builtin"
  If fso.FolderExists(srcBuiltin) Then
    If Not fso.FolderExists(exeBuiltin) Then fso.CreateFolder exeBuiltin
    Dim f
    For Each f In fso.GetFolder(srcBuiltin).Files
      If LCase(fso.GetExtensionName(f.Name)) = "xml" Then
        fso.CopyFile f.Path, exeBuiltin & "\" & f.Name, True
      End If
    Next
  End If
  sh.Run Quote(exe), 1, False
  WScript.Quit 0
End If

MsgBox "ABLE: neither source\align_brex.py nor packaging\able_v1.0.0\Evaluate.exe found under " & dev, vbCritical, "ABLE"
WScript.Quit 1

Function Quote(s)
  Quote = """" & Replace(s, """", """""") & """"
End Function
