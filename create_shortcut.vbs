Set WshShell = CreateObject("WScript.Shell")
Set objShell = CreateObject("Shell.Application")

' 创建桌面快捷方式
DesktopPath = WshShell.SpecialFolders("Desktop")
Set Shortcut = WshShell.CreateShortcut(DesktopPath & "\会议纪要生成器.lnk")

Shortcut.TargetPath = "F:\会议纪要\Meeting_Minutes\start.bat"
Shortcut.WorkingDirectory = "F:\会议纪要\Meeting_Minutes"
Shortcut.Description = "上传录音/文本，自动生成会议纪要"
Shortcut.IconLocation = "shell32.dll,46"

Shortcut.Save

MsgBox "桌面快捷方式已创建！" & vbCrLf & "双击桌面上的「会议纪要生成器」即可启动。", vbInformation, "搞定"
