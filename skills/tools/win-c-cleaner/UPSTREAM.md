# win-c-cleaner 来源与复测

| 项目 | 记录 |
| --- | --- |
| 上游 | [Gutiz/win-c-cleaner](https://github.com/Gutiz/win-c-cleaner) |
| 导入目录 | [skills/win-c-cleaner](https://github.com/Gutiz/win-c-cleaner/tree/9b03507241def93e76723b2aa83a3d16214b654f/skills/win-c-cleaner) |
| 固定提交 | [9b03507241def93e76723b2aa83a3d16214b654f](https://github.com/Gutiz/win-c-cleaner/commit/9b03507241def93e76723b2aa83a3d16214b654f) |
| 来源分支 | `release`，包含 `v1.0.0` 标签之后的 Windows PowerShell 5.1 和备份修复 |
| 导入日期 | 2026-12-24 |
| 许可 | [Apache-2.0](LICENSE)，随附该提交的[根目录许可证](https://github.com/Gutiz/win-c-cleaner/blob/9b03507241def93e76723b2aa83a3d16214b654f/LICENSE)。上游 README 标注 MIT，与该文件不一致。 |

本地维护 `SKILL.md`、上游的 13 个脚本和 JPocket 新增的 `scripts/_AppCache.ps1`。运行时不读取上游，不自动更新。

## JPocket 的修改

- 入口和报告默认只读。去掉 `-YesAll`，按需做耗时扫描。保留 UTF-8 BOM 供 Windows PowerShell 5.1 读取中文。检查系统版本、位数和系统目录。系统工具用绝对路径，检查退出码。DISM 使用英文输出，驱动清单使用结构化数据，避免按本地化文本猜测版本。
- 临时文件限定类别和目录，跳过链接和近期文件，逐个检查后删除。回收站限 C 盘并单独确认。不清理 Prefetch，不停启更新服务。更新缓存由 Windows 存储设置管理。
- JPocket 0.13.0 在阶段 1 增加 `ChromeCache` 和 `FeishuCache`，按应用分别预览和执行。`-CacheType` 可限定普通、代码或 GPU 缓存。只枚举已知配置路径和缓存文件格式，保留 `CacheStorage`，执行前及分批处理时检查后台进程。
- 扫描遇到不可读目录时汇总跳过数，继续检查其他位置。Windows PowerShell 5.1 仅在预览时允许用相互匹配的 Local、Roaming 已知目录核对缺失的用户根路径。
- 关闭休眠、DISM 清理和 UWP 卸载均须显式执行。移除自动修改分页文件和批量卸载 UWP 的路径。分页文件、应用迁移、OEM 卸载交给系统界面，避免以管理员身份执行注册表命令。
- 旧驱动按原始 INF、提供者和类别分组。排除在用、启动关键、系统内置和指定打印驱动。移除外部脚本生成与执行路径，改为复查单个 OEM 编号。仅调用 [PnPUtil 的普通删除](https://learn.microsoft.com/windows-hardware/drivers/devtest/pnputil-command-syntax)，不传强制移除或卸载设备的参数。
- OEM 恢复包一次只处理一个文件，拒绝链接和同卷备份。确认前后校验源文件，每次使用独立备份目录，保留相对路径，不覆盖已有文件，检查大小和 SHA-256 后才删除原件。

## 更新方法

1. 在仓库外查看新提交。用上表的完整提交号与候选提交比较 `skills/win-c-cleaner/`、`LICENSE`、可能新增的 `NOTICE` 和上游测试。保留适用的版权、署名及许可声明。
2. 逐项合并差异，复核命令参数、目标范围和失败处理，保留本地确认与备份保护。更新本表的提交号、日期和修改说明。
3. 在 JPocket 根目录运行以下测试，再按仓库流程升版和验证。

```powershell
powershell.exe -NoProfile -NonInteractive -File tests/win-c-cleaner.ps1
pwsh.exe -NoProfile -NonInteractive -File tests/win-c-cleaner.ps1
python scripts/jpocket.py validate
```

测试在临时目录中验证真实文件操作，以模拟数据替代系统查询、卷信息和系统命令。它们不验证特定设备的驱动兼容性、系统恢复能力或实际可释放空间。涉及系统变更的端到端复测应使用可还原的 Windows 虚拟机。
