# UDM to CSP · V3.2

Windows 上将优动漫 PAINT 的工作区、自动动作、快捷键等设置迁移到 CLIP STUDIO PAINT。保留 CSP 已有的工具、笔刷和材质，不提供笔刷导入。

## 只导入工具快捷键

1. 保存作品，正常退出两款绘画软件及 CLIP STUDIO 启动器。将压缩包解压到新文件夹，避免混入旧版脚本。
2. 双击 `Tool-Keys.cmd`，确认优动漫和 CSP 的用户配置目录。工具按键相关功能需要 Python 3.10+，只用标准库。
3. 核对匹配结果和共用按键。输入所需编号（例如 `1,3`），再输入 `YES` 写入。直接回车取消。
4. 打开 CSP 验证。若要撤销，关闭软件后运行 `Undo-Tool-Keys.cmd`。

脚本按类别和唯一标识或名称匹配已有工具。找不到目标或无法唯一匹配时跳过。只更新所选工具的 NodeShortCutKey 字段，不新增工具，不迁移材质，不修改通用快捷键。请核对同名工具和菜单按键冲突。

## 其他入口

| 入口 | 功能 |
| --- | --- |
| Run-Migration.cmd 选 2 | 迁移工作区、自动动作、工具栏、色板等。只有输入 ALL 才整套替换 Shortcut 目录，包括修饰键。 |
| Save-CSP-Keys.cmd | 保存当前 CSP 工具按键快照。 |
| Restore-CSP-Keys.cmd | 将快照中的按键应用到选定的现有工具。 |
| Restore-Backup.cmd | 恢复配置备份。旧版备份中的 Tool、BrushPreset、BrushSize 一律跳过。 |
| Inspect-Keys.cmd | 只读导出数据库结构，不需要 Python。 |

切换工作区时可取消勾选快捷键设置，避免覆盖当前按键。按键快照不包含工具本体，不能恢复已删除的工具。写入前会在 CSP 用户配置目录旁的 CSP_BrushKeys_V3 中保留本地工具库安全副本和操作记录。请勿上传这些私人文件。

两端已确认存在 NodeShortCutKey 字段，实际值编码和版本兼容性尚未在 Windows 实机验证。仅支持可识别的文本键。运行模拟测试可使用 `python -m unittest -v`。
