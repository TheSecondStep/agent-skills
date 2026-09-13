# Agent Skills

个人维护的 coding agent skills 集合，供 Codex、Claude Code 等支持 Agent Skills 的工具使用。每个 skill 独立放在 `skills/<name>/`，可单独安装；以后新增 skill 不需要安装其他目录。

## 当前 Skills

| Skill | 用途 | 说明 |
|---|---|---|
| [vps-proxy-beginner](skills/vps-proxy-beginner/README.md) | 零基础个人 VPS 代理部署、已有节点接入新设备、验收与维护 | [入口](skills/vps-proxy-beginner/SKILL.md) · [验证记录](skills/vps-proxy-beginner/VALIDATION.md) |

## 安装单个 Skill

克隆本仓库或下载源码，将需要的 `skills/<name>` **整个目录**复制到以下任一位置，保留目录原名：

| Agent | 个人安装 | 项目安装 |
|---|---|---|
| Codex | `~/.agents/skills/<name>/` | `.agents/skills/<name>/` |
| Claude Code | `~/.claude/skills/<name>/` | `.claude/skills/<name>/` |

`~` 是运行 Agent 的用户主目录。不要将整个仓库复制成一个 skill；所选目录下应直接有 `SKILL.md`。同名 skill 已存在时先比较和备份。

以 VPS skill 为例，Codex 使用 `$vps-proxy-beginner`，Claude Code 使用 `/vps-proxy-beginner`。具体前提、执行范围、授权边界和未实测限制见各自 README。

## 目录约定

```text
skills/
  vps-proxy-beginner/
    SKILL.md
    README.md
    VALIDATION.md
    references/
    examples/
    scripts/
```

新增 skill 时使用独立名称和有效的 `name`、`description` YAML 入口，更新上方目录表。只有确有需要才增加脚本，记录验证方法及未实测项。

## 配置与隐私

仓库只保存说明、脚本和无真实凭据的示例。真实配置放在仓库和已安装 skill 之外的私有目录；不提交密码、私钥、节点链接、二维码、数据库、订阅令牌或真实部署日志。

自动脚本的存在不等于已经通过实机部署验证。按各 skill 的计划、权限和验收要求运行，不直接执行未经检查的命令。
