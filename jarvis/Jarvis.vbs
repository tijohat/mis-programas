' Abre JARVIS: levanta el servidor local (oculto) y la ventana de voz en Edge.
Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
carpeta = fso.GetParentFolderName(WScript.ScriptFullName)
sh.CurrentDirectory = carpeta
On Error Resume Next
Set http = CreateObject("MSXML2.XMLHTTP")
http.Open "GET", "http://127.0.0.1:8765/estado", False
http.Send
corriendo = (Err.Number = 0)
On Error GoTo 0
If Not corriendo Then
  sh.Run "pythonw """ & carpeta & "\servidor.py""", 0, False
  WScript.Sleep 1500
End If
edge = sh.ExpandEnvironmentStrings("%ProgramFiles(x86)%") & "\Microsoft\Edge\Application\msedge.exe"
sh.Run """" & edge & """ --app=http://127.0.0.1:8765 --start-maximized --autoplay-policy=no-user-gesture-required", 1, False
