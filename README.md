# Agent Skills

个人维护的 coding agent skills 集合，供 Codex、Claude Code 等支持 Agent Skills 的工具使用。每个 skill 独立放在 `skills/<name>/`，可单独安装；以后新增 skill 不需要安装其他目录。

## 当前 Skills

| Skill | 用途 | 说明 |
|---|---|---|
| [design-system-page](skills/design-system-page/SKILL.md) | 根据项目设计规范、样式和组件生成交互式设计系统展示页 | [页面与验收](skills/design-system-page/references/page.md) · [离线生成工具](skills/design-system-page/references/generator.md) |

## 安装单个 Skill

克隆本仓库或下载源码，将需要的 `skills/<name>` **整个目录**复制到以下任一位置，保留目录原名：

| Agent | 个人安装 | 项目安装 |
|---|---|---|
| Codex | `~/.agents/skills/<name>/` | `.agents/skills/<name>/` |
| Claude Code | `~/.claude/skills/<name>/` | `.claude/skills/<name>/` |

`~` 是运行 Agent 的用户主目录。不要将整个仓库复制成一个 skill；所选目录下应直接有 `SKILL.md`。同名 skill 已存在时先比较和备份。

## 使用示例

在目标项目中调用 `$design-system-page`（Codex）或 `/design-system-page`（Claude Code），也可以指定模块。

```text
$design-system-page 为当前项目生成交互式设计系统展示页，展示设计变量、组件状态和典型业务场景。
```

优先读取模块适用的 `DESIGN.md`。没有适用文档时，从主题配置、样式与组件中提取，并标明来源。默认输出 `design-system/index.html`。

离线脚本需要 Python 3.10+。读取 YAML 需要 PyYAML，提取 CSS 和检查页面需要 Python Playwright 及可用的浏览器。使用脚本时将生成指南中的 `S` 设为实际安装目录。

## 目录约定

```text
skills/
  design-system-page/
    SKILL.md
    agents/
    assets/
    references/
    scripts/
```

新增 skill 时使用独立名称和有效的 `name`、`description` YAML 入口，更新上方目录表。只有确有需要才增加脚本，记录验证方法及未实测项。

## 配置与隐私

仓库只保存可复用的说明、模板、脚本和示例。请将项目私有配置、真实凭据、生成页面和验证截图保存在仓库外。
