优动漫 PAINT → CLIP STUDIO PAINT 配置迁移 V2（Windows）

已知问题：模式 2 和 3 导入笔刷时可能丢失材质。即使压感正常，铅笔也可能失去颗粒感。
建议选择模式 1（标准），保留 CSP 现有笔刷。如需迁移笔刷，请从优动漫导出 .sut 文件，再拖入 CSP 的子工具面板。

使用步骤
1. 让优动漫和 CSP 各正常启动一次；在优动漫中将工作区注册、保存。
2. 保存作品并完全退出两款软件（包括 CLIP STUDIO 启动器）。
3. 完整解压本包，双击 Run-Migration.cmd。
4. 核对自动识别的配置目录。手动填写时，请输入用户配置目录
   （如 Documents\Unicorn\UDMPaintVer1_5_0），不是软件安装目录。
   CSP 新版本的典型路径：
   %APPDATA%\CELSYSUserData\CELSYS\CLIPStudioPaintVer1_5_0
   软件实际保存位置可能随版本、语言、OneDrive 设置改变。
5. 选模式：1 标准（推荐）、2 扩展（增加子工具/笔刷配置）、
   3 高级（再加 Preference 环境设置，可能包含设备相关配置）。
   实际不存在或为空的配置目录会跳过，不清空目标中的对应配置。
6. 核对检测结果和目标路径，输入 Y 确认。迁移会替换同名配置，不做合并。
7. 启动 CSP，检查 Window > Workspace 中注册的工作区，
   Window > Auto Action 中的自动动作，以及快捷键、快速访问等。

恢复
关闭两款软件，双击 Restore-Backup.cmd，选择 CSP 配置目录，
再选择此前的备份编号。输入 Y 恢复。
恢复会重新备份当前 CSP 配置，不覆盖最初的迁移备份。
备份目录位于 CSP 用户配置目录的同级目录中，
名字为 CSP_MigrationBackup_日期_随机码，内有 original 和 manifest.json。
如果自动恢复失败，请保留备份，不要删除文件。

范围
标准：Shortcut、WorkSpace、Action、ToolBar、QuickMenu、ColorSet、
      BrushSize、ColorBlend、ColorGuide。
扩展：Tool、BrushPreset。
高级：Preference。
实际迁移仅针对来源有内容的允许列表目录；
缺失项会在终端明确显示。
不复制完整素材库、账号、授权、绘画作品或应用安装文件。
绑定自定义素材的笔刷/动作、依赖其他素材数据的设定可能不能正常使用。
工作区文件可以包含已注册布局与设置，但应用当前窗口位置可能另行保存。

注意
这是非官方、本地配置复制方案，跨优动漫与 CSP 版本/语言的兼容性未经实机验证。
若动作不能读取，可在优动漫自动动作菜单中导出各 .laf 组，在 CSP 的 Auto Action
面板菜单中使用 Import set 导入；若工作区未自动激活，可在 Window > Workspace
选择已注册布局。不要直接复制整个 Unicorn 或 CELSYS 数据目录。
脚本无需管理员权限；启动器仅对本次 PowerShell 进程放宽执行策略。
复制文件先暂存并校验 SHA-256，随后备份原文件夹；异常时尝试回滚。
本包已检查文件结构与代码，未能在真实 Windows / 优动漫 / CSP 环境测试。
