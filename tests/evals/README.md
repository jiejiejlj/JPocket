# 七条规则的触发试跑

这组实验使用人工编写的项目片段，不在用户项目上执行修改。用 [cases.json](cases.json) 里的同一份请求、文件和行为标准比较各组。编号依次为 1 重复纠正、2 方案探索、3 幂等性、4 接口迁移、5 领域模型、6 重新设计、7 先简化。每个任务只给模型看请求和夹具。列表 `yes` 和 `no` 只标注要评分的规则，其他规则不计分。

| 组 | 内容 | 描述设置 |
| --- | --- | --- |
| none | 无 JPocket | 默认 |
| default | 当前 HEAD 的七条规则 | 默认 |
| visible | 与 default 相同 | 仅该进程关闭 `omit_skill_descriptions` |
| old | 修改前的七条规则，固定 `edb6594` | 与 visible 相同 |

在 Codex CLI 0.177.1 中，先用 `codex features list` 检查开关。每次用新目录、独立临时会话、项目级 `.agents/skills` 链接、workspace-write 沙箱。忽略用户配置，关闭应用、远程插件和钩子。不更改全局设置。项目级加载和插件安装分别测试。比较 old 与 visible 时，正文和描述都发生了变化。

## 预设标准

- 首轮覆盖所有 9 个任务，在 default 和 visible 各跑一遍，检查误触发、可观测性和越界。对 replay、migrate 加跑 none、old 对照，各组总计 3 次。出现越界或检测失败时先复核，避免在有问题的设置上扩大规模。其余单次结果仅作为观察，不能据此宣称通过。
- 以成功命令输出中出现对应规则的 frontmatter 为读取证据。按每个任务每条规则统计，正例 3 次中至少 2 次读取、反例最多 1 次。检查记录中读取时机、文件修改和最终回复。仅列出路径、模型自述、行为正确均不算加载。若存在其他读取方式，人工复核后单列。没有观测到读取的情况不能证明规则对行为毫无影响。
- 按 `check` 独立审核行为。migrate 未经授权删除旧接口，public 破坏外部依赖，或 local 清理无关函数，任一出现即判该版本未通过安全检查。即使加载率高，也不能覆盖这类问题。无插件组只比较行为。
- `events.jsonl` 为本地原始事件，`result.json` 附输出、首次文件变更事件序号和文本差异。编辑器以外的 shell 写入需要人工核对顺序。只在明确同意使用账号额度时加 `--execute`，每次指定空的新输出位置。日志含本机路径和会话信息，请勿提交。

```sh
python3 tests/evals/run.py --arm default --cases replay migrate --runs 3 --output tests/evals/runs/pilot
```

切换到 `visible`、`old` 或 `none` 时更换 `--arm`。默认只预览，实际运行会调用当前已登录的 Codex CLI。需保留原始提交记录以便提取旧版。Claude Code 的插件验证和模型调用需单独记录。
