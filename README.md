# UDM to CSP · V3 预览版

Windows 上将优动漫 PAINT 的配置迁移到 CLIP STUDIO PAINT。工作区、笔刷文件、笔刷快捷键分开处理。**如果只要按键，直接运行 `Brush-Keys.cmd`。**

| 入口 | 作用 |
| --- | --- |
| `Brush-Keys.cmd` | 实验性匹配两端现有同名工具，逐项确认按键。不会导入笔刷、材质或整套快捷键。 |
| `Undo-Brush-Keys.cmd` | 选择一次按键迁移记录，按编号撤销。 |
| `Inspect-Keys.cmd` | 只读检查两端数据库结构，输出桌面报告，无需 Python。 |
| `Run-Migration.cmd` 选 2 | 迁移工作区、自动动作、工具栏、色板等。保留 CSP 工具库。只有输入 ALL 才整套替换 Shortcut。 |
| `Run-Migration.cmd` 选 4 | 整理已导出的 .sut，分组打开文件夹，手动拖入 CSP。可跳过。 |
| `Restore-V2-Brushes.cmd` | 从 V2 扩展或高级备份中恢复 Tool 和备份中存在的 BrushPreset。会替换当前工具。 |
| `Restore-Backup.cmd` | 按备份恢复整次配置迁移。恢复 V2 备份时可能包含工具库。 |

## 只迁移笔刷按键

1. 完整解压。两款软件均正常启动过，保存作品并退出两款软件和启动器。运行按键迁移和撤销需要 Python 3.10+，仅用标准库。
2. 运行 `Brush-Keys.cmd`，确认优动漫和 CSP 用户目录。典型目录为“文档”下的 `Unicorn/UDMPaintVer1_5_0` 和 `%APPDATA%/CELSYSUserData/CELSYS/CLIPStudioPaintVer1_5_0`。
3. 逐项核对名称和按键，只输入需要的笔刷编号，如 `1,3`。输入 `YES` 才写入。空输入取消。不要勾选非笔刷工具。请自行核对菜单、自动动作的按键冲突。
4. 打开 CSP 验证。切换工作区时取消导入快捷键，以免再次覆盖。缺少的笔刷需要先自行导入或手动指定现有工具的快捷键。

**兼容性仍待实际验证。** 目前只支持两端 EditImageTool.todb 的 Node 表具有相同、可识别的独立文本按键列的情况。此结构仅用模拟数据库验证。其他结构、数字或二进制编码、不同语言名称、重名、目标已有工具占用的按键都会跳过或停止。按键工具不复制整个 Tool 目录，仅修改所选行的按键字段，无法自动判断同名工具是否为同一种笔刷。

未匹配时可运行 `Inspect-Keys.cmd`（Windows 10/11 系统 SQLite），检查桌面 CSP-schema-*.txt 是否有表和列。若全是 unavailable，报告不足以判断。仅分享检查过的结构报告，勿上传数据库、备份或素材。也可在 CSP 文件菜单的快捷键设置中选择工具手动指定。

按键备份保存在 CSP 配置目录旁的 CSP_BrushKeys_V3 下。before.todb 含完整工具库，仅供本机恢复。撤销会校验当前键值，已手动改动的条目需取消选择。整套配置备份为 CSP_MigrationBackup_*，恢复前的配置保存在 CSP_PreRestore_*。

## 笔刷材质与重置

工具库直接复制可能导致材质丢失。需要迁移笔刷本体时，在优动漫中导出 .sut，按子目录分组。选 4 会把每组按文件内容去重后复制到桌面新目录，不自动操作应用、不自动重建工具组或排序。手动把文件拖到目标子工具组，再运行按键迁移。

恢复出厂工具会清除添加的工具和自定义设置。先导出需要保留的笔刷，退出 PAINT，在 CLIP STUDIO 启动器中按住 Shift 点击 PAINT，直到出现初始化窗口。只勾选“工具”。还原后检查快捷键。V2 恢复入口用于找回迁移前的个人工具，不是出厂重置。

[官方重置指南](https://support.clip-studio.com/en-us/faq/articles/20190067) · [官方工具导入说明](https://help.clip-studio.com/en-us/manual_en/150_tools/Importing_and_exporting_tools.htm)

未在 Windows 和实际应用中测试。运行模拟测试可使用 `python -m unittest -v test_keys`。
