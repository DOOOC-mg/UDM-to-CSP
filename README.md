# UDM to CSP · V3.1 预览版

Windows 上将优动漫 PAINT 的配置迁移到 CLIP STUDIO PAINT。工作区、笔刷文件、笔刷快捷键分开处理。**如果只要按键，直接运行 `Brush-Keys.cmd`。**

| 入口 | 作用 |
| --- | --- |
| `Brush-Keys.cmd` | 实验性匹配两端已有的工具，逐项确认按键。不会导入笔刷、材质或整套快捷键。 |
| `Undo-Brush-Keys.cmd` | 选择一次按键迁移记录，按编号撤销。 |
| `Inspect-Keys.cmd` | 只读检查两端数据库结构，输出桌面报告，无需 Python。 |
| `Run-Migration.cmd` 选 2 | 迁移工作区、自动动作、工具栏、色板等。保留 CSP 工具库。只有输入 ALL 才整套替换 Shortcut。 |
| `Prepare-Brushes.cmd` 或选 4 | 扫描 CSP，整理 .sut，跳过同名，手动拖入 CSP。 |
| `Save-CSP-Keys.cmd` 或选 5 | 重置前保存现有 CSP 工具按键快照。 |
| `Restore-CSP-Keys.cmd` 或选 6 | 从快照匹配重置后的工具，预览并选择要恢复的按键。 |
| `Restore-V2-Brushes.cmd` | 从 V2 扩展或高级备份中恢复 Tool 和备份中存在的 BrushPreset。会替换当前工具。 |
| `Restore-Backup.cmd` | 按备份恢复整次配置迁移。恢复 V2 备份时可能包含工具库。 |

## 推荐流程

**若已完成 V2 迁移且工作区、自动动作正常，跳过选项 2。** 需要这两项时先选 2。之后整理笔刷，最后再匹配按键。选项 1、4、5、6 需要 Python 3.10+。

1. 需要重置时先保存按键快照，核对可识别数量，并另外导出重要的 .sut。快照不含笔刷或材质，不保证所有按键均可恢复。已经重置且没有快照时，可改从优动漫读取。
2. 两端软件退出后运行 Prepare-Brushes.cmd，选择已导出的 .sut 根目录。程序只读扫描 CSP 所有工具名称，忽略大小写、全半角和首尾空白。文件名或识别出的内部名称与 CSP 重复则跳过。批内同名只保留按路径排序的首个可用文件。内部名不明默认跳过，只有能保证文件名等于原笔刷名时才输入 NAME。先查看 Report.txt，手动将 Ready 下需要的文件拖入 CSP，原始文件保持不变。已存在但缺材质的同名笔刷也会跳过，程序不会替换或修复它。若全部跳过则没有 Ready 目录。
3. 退出 CSP 后选 1 从优动漫读按键，或选 6 从重置前快照读按键。两种来源按需选用。按键迁移独立于笔刷导入，允许为已有同名工具指定按键。按键快照 keys.json 包含工具名称、标识和按键，仅供本地使用。

## 只迁移笔刷按键

1. 完整解压。两款软件均正常启动过，保存作品并退出两款软件和启动器。运行按键迁移和撤销需要 Python 3.10+，仅用标准库。
2. 运行 `Brush-Keys.cmd`，确认优动漫和 CSP 用户目录。典型目录为“文档”下的 `Unicorn/UDMPaintVer1_5_0` 和 `%APPDATA%/CELSYSUserData/CELSYS/CLIPStudioPaintVer1_5_0`。
3. 逐项核对名称和按键，只输入需要的笔刷编号，如 `1,3`。输入 `YES` 才写入。空输入取消。不要勾选非笔刷工具。请自行核对菜单、自动动作的按键冲突。
4. 打开 CSP 验证。切换工作区时取消导入快捷键，以免再次覆盖。缺少的笔刷需要先自行导入或手动指定现有工具的快捷键。

**兼容性仍待实际验证。** 已核对两端的 Node.NodeShortCutKey 字段，实际值编码仍未知。只支持可识别的文本键。按工具类别及唯一默认标识、素材 UUID、节点 UUID、同名依次匹配，歧义跳过。工具和组的分类依赖 NodeVariantID，预览后只选你确认的项。允许多个工具共用一个键。工具库仅更新所选行的按键列。未在真实 CSP 环境测试。

未匹配时可运行 `Inspect-Keys.cmd`（Windows 10/11 系统 SQLite），检查桌面 CSP-schema-*.txt 是否有表和列。若全是 unavailable，报告不足以判断。仅分享检查过的结构报告，勿上传数据库、备份或素材。也可在 CSP 文件菜单的快捷键设置中选择工具手动指定。

按键备份保存在 CSP 配置目录旁的 CSP_BrushKeys_V3 下。before.todb 含完整工具库，仅供本机恢复。撤销会校验当前键值，已手动改动的条目需取消选择。整套配置备份为 CSP_MigrationBackup_*，恢复前的配置保存在 CSP_PreRestore_*。

## 笔刷材质与重置

工具库直接复制可能导致材质丢失。需要迁移笔刷本体时，在优动漫中导出 .sut，按子目录分组。选 4 会在跨组查重后复制到桌面新目录，不自动操作应用、不自动重建工具组或排序。手动把文件拖到目标子工具组，再运行按键迁移。

恢复出厂工具会清除添加的工具和自定义设置。先导出需要保留的笔刷，退出 PAINT，在 CLIP STUDIO 启动器中按住 Shift 点击 PAINT，直到出现初始化窗口。只勾选“工具”。还原后检查快捷键。V2 恢复入口用于找回迁移前的个人工具，不是出厂重置。

[官方重置指南](https://support.clip-studio.com/en-us/faq/articles/20190067) · [官方工具导入说明](https://help.clip-studio.com/en-us/manual_en/150_tools/Importing_and_exporting_tools.htm)

未在 Windows 和实际应用中测试。运行模拟测试可使用 `python -m unittest -v`。
