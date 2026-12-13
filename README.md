# JPocket

一个随身携带的 agent skill 口袋：同一份 skill，Claude Code、Codex 以及其他支持 Agent Skills 的工具都能直接安装使用。

> **English:** JPocket is a pocket of agent skills packaged as a Claude Code plugin and a Codex plugin from one `skills/` folder.
> Install it in Claude Code with `/plugin marketplace add jiejiejlj/JPocket` then `/plugin install jpocket@jpocket`,
> in Codex with `codex plugin marketplace add jiejiejlj/JPocket` then `codex plugin add jpocket@jpocket`,
> or in any other Agent Skills tool with `npx skills add jiejiejlj/JPocket`.

## 安装

### Claude Code

在 Claude Code 里运行：

```
/plugin marketplace add jiejiejlj/JPocket
/plugin install jpocket@jpocket
```

Claude Code 2.1.275 及以上也可以一步完成：`/plugin install jpocket --marketplace jiejiejlj/JPocket`。

装好后 skill 显示为 `jpocket:<skill名>`。

### Codex

```
codex plugin marketplace add jiejiejlj/JPocket
codex plugin add jpocket@jpocket
```

如果当前版本没有 `codex plugin add`，运行第一条命令后，在 Codex App 的插件列表里安装 JPocket。

在本项目测试的 Codex CLI 0.177.1 中，默认提供给模型的技能列表显示名称和路径，省略描述。想让描述也参与技能选择，可以单次运行 `codex -c features.omit_skill_descriptions=false`。用 `codex features list` 核对本机开关。显示描述仍不能保证规则一定触发。

### 其他工具

```
npx skills add jiejiejlj/JPocket
```

## 更新

- Claude Code：`claude plugin marketplace update jpocket`，再运行 `claude plugin update jpocket@jpocket`，重启后生效。
- Codex：`codex plugin marketplace upgrade jpocket`。

## 按项目启用知识维护

JPocket 用 `mgr-` 标识管理类 Skill。可以分别告诉 Agent「为这个项目启用[领域术语表维护](skills/mgr-maintain-domain-glossary/SKILL.md)」或「为这个项目启用[设计决策记录](skills/mgr-record-design-decisions/SKILL.md)」。也可以等第一次有内容需要记录时，再选择持续维护、只记录这一次或跳过。

启用后，Agent 会把对应约定写入项目使用的 `AGENTS.md`、`CLAUDE.md` 或等效文件。已有资料沿用原位置。没有现成文档时，Agent 在首条内容确认后才创建 `GLOSSARY.md` 或 `docs/adr/` 下的记录。可以单独关闭任一项，已有资料保留。

如果项目指令已引用 0.7.0 的这两个 Skill，请把对应名称的前缀从 `rule-` 改成 `mgr-`。其他规则名称不变。

## 全项目一致性审核

手动调用 [`audit-project-consistency`](skills/audit-project-consistency/SKILL.md) 即可从项目根目录开始审核，无需事先列出待核对的说法。Agent 对照现行文档、术语、决策、配置、接口、实现和测试，报告冲突双方的位置、影响、验证建议和未覆盖的范围。审核只读，不会自动修改资料或启用持续维护。

日常使用 `mgr-*` 时不会自动启动这项审核。如果想评估给 Agent 的指令是否冗余或有必要保留，使用 [`audit-agent-docs`](skills/audit-agent-docs/SKILL.md)。

## 开发

所有 skill 都在 `skills/<名字>/SKILL.md`。仓库约定见 [AGENTS.md](AGENTS.md)。

编写或审核 `rule-*` 时，参阅 [Rule 类 Skill 编写指南](docs/rule-skill-guide.md)，了解触发条件、正文格式、授权边界和复测方法。管理类 Skill 的授权边界和复测场景见[管理类 Skill 指南](docs/mgr-skill-guide.md)。

```
python3 scripts/jpocket.py new <名字>      # 从模板新建 skill
python3 scripts/jpocket.py validate        # 检查所有 skill 和插件清单
python3 scripts/jpocket.py bump <版本号>    # 同时修改两个 plugin.json 的版本号
python3 scripts/jpocket.py check-bump      # 和 main 比，检查改了 skill 有没有升版本
python3 scripts/jpocket.py link            # 把 skill 软链接到 ~/.claude/skills 和 ~/.agents/skills
python3 scripts/jpocket.py unlink          # 移除这些链接
```

在自己的电脑上，`link` 和安装插件二选一，否则同一个 skill 会出现两次。

脚本只依赖 Python 3.9+ 标准库。测试：`python3 -m unittest discover -s tests -v`。

## 许可证

JPocket 采用 [MIT 许可证](LICENSE)。其中七条规则改编自 Lauren Tan（poteto）的 [pstack](https://github.com/cursor/plugins/tree/main/pstack)，[深模块设计规则](skills/rule-design-deep-modules/SKILL.md)和两个项目知识管理 Skill 分别改编自 Matt Pocock 的 [codebase-design](https://github.com/mattpocock/skills/tree/8497ce434abe59d36dc159ef47d46b4f84912c4f/skills/engineering/codebase-design) 和 [domain-modeling](https://github.com/mattpocock/skills/tree/8497ce434abe59d36dc159ef47d46b4f84912c4f/skills/engineering/domain-modeling)。详见[第三方声明](THIRD_PARTY_NOTICES.md)。
