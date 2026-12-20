# RC2 原生系统复验单

使用本机原生 Python 3.10+，提前准备 Pillow 9+ 和 PyYAML 6+。脚本与原始 RC2 外包放同一目录。只运行可信副本。先核对原包 SHA256 为 `bfcfbb6eda60ad3321bd9abc33d60fbb831542733876eec10a846ed220709494`。脚本也会在解压和执行安装器前核对摘要。

Windows PowerShell，使用本机 Python 启动器或将 py -3 换成已备好依赖的 python。

```powershell
Get-FileHash .\video-notes-4.0.0rc2.zip -Algorithm SHA256
py -3 .\audit_rc2.py .\video-notes-4.0.0rc2.zip | Out-File -Encoding utf8 windows.json
$LASTEXITCODE
Get-Content windows.json
```

macOS 终端，记录芯片架构及是否经 Rosetta 运行。

```bash
shasum -a 256 video-notes-4.0.0rc2.zip
python3 audit_rc2.py video-notes-4.0.0rc2.zip > macos.json
echo $?
cat macos.json
```

每次换新结果文件名。仅退出码 0、ok 为 true、五组检查齐全且 system 与目标系统相符时，记该机 Python 路径通过。Windows 对应 Windows，macOS 对应 Darwin。WSL 结果单列 Linux。失败时保留原始 JSON、标准错误和最后完成项，排除依赖后另存复验。日志可能含本地路径，分享前脱敏。

脚本只在系统临时目录工作。核对安装器、内包、清单和版本，检查拒绝覆盖，复制内置示例，预览、建索引、搜索两篇，再导出到模拟既有库、重复应用并解除管理，最后恢复索引前副本。退出清理临时目录。

## 每台主机另存一份

日期 ____　系统版本与架构 ____　Python 与依赖 ____　文件系统 ____　外包摘要 ____　证据目录 ____　耗时 ____

|专项|记录方式|实际结果与证据|
|---|---|---|
|原生 Python|保留 JSON、退出码和失败详情|未测|
|Bash 与媒体|记录 Bash 4.3+ 来源、ffmpeg 和 ffprobe 版本，在隔离副本按 INSTALL.md 跑 selftest，记 5 项结果|未测|
|宿主发现|隔离用户目录下分别核对 Codex、DSH 安装前、安装后、移出后的来源、路径与数量|未测|
|Obsidian|在测试库核对一跳与两跳、中文链接、配图和退出后手记|未测|
|CPU ASR|获准的本地短音频，记录实际设备、精度、回退、分段与时间边界|未测|
|Windows NVIDIA|按实际硬件检查 DLL、显式 GPU 和自动回退。缺卡单列|未测|

补充专项只在有相应条件时运行。使用隔离工作区、队列和测试 Vault，保留原有安装。Python 检查通过后仍须分别报告各专项。
