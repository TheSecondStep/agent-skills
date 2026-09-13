# 零基础 VPS 代理节点 skill

这是供 coding agent 执行的 skill，包含受限的新机自动配置脚本，用户无需编写脚本。需要一台能运行本地 Codex 或 Claude Code 的 Windows/macOS 电脑和网络。支持两种入口：从新购 VPS 开始部署个人代理；或将已自行参考教程搭建好的个人节点接入其他电脑、手机。后者不要求原部署由本 skill 完成，有有效节点资料时也无需 SSH/root 权限。账号和支付由本人操作，工具不足时给出最少人工步骤。不支持 Linux 桌面、已有业务服务器改造、商家迁入或多人运营。

新部署时 Agent 自动检测 VPS 的实际系统和 CPU，不要求用户预先确认版本。当前脚本适配 Debian 12/13、Ubuntu 22.04/24.04、Rocky Linux 9 的 x86_64/systemd 新机；未知系统先核验，不自动重装。系统适配已做隔离分支测试，尚无多系统实机认证。使用 S-UI、VLESS Reality 主用与 TUIC 备用；客户端覆盖 Windows/macOS 的 v2rayN、Android 的 NekoBox、iPhone 的 Shadowrocket（适用 Mac 也可选）。只展开所选设备。TUIC 默认使用自有域名和有效证书，可能增加域名费用；同机主备不提供服务器容灾。已有节点接入保留实际协议、端口和参数，不套用新机默认值，也不要求重装服务器。

## 安装

先解压 ZIP，找到直接包含 `SKILL.md` 的 `vps-proxy-beginner` 文件夹；复制整个文件夹，不能只复制入口，也不能多套一层同名目录。以下 `~` 表示运行 Agent 的用户主目录，不是项目目录。

| Agent | 个人安装目录 | 项目安装目录 | 调用 |
|---|---|---|---|
| Codex | `~/.agents/skills/vps-proxy-beginner/` | `.agents/skills/vps-proxy-beginner/` | `$vps-proxy-beginner`；CLI/IDE 可先 `/skills` |
| Claude Code | `~/.claude/skills/vps-proxy-beginner/` | `.claude/skills/vps-proxy-beginner/` | `/vps-proxy-beginner` |

Windows 原生 Agent 的 `~` 通常为 `%USERPROFILE%`，可在资源管理器地址栏输入 `%USERPROFILE%\.agents\skills` 或 `%USERPROFILE%\.claude\skills` 后创建缺少的文件夹。macOS 在 Finder“前往文件夹”输入相应 `~` 路径。只选择一处安装以免重复发现。同名目录已存在时先备份并比较，不直接覆盖。

若 Agent 实际运行在 WSL/远端，目录属于那个运行环境；本包仍要求检查 Windows/macOS 主机能力，不能把 Linux 容器误作用户电脑。新手优先用本地 Agent。托管云会话不能保证继承电脑上的个人 skill 或操作手机。

安装后新开会话。Codex 通常自动发现，未显示则重启；Claude 新建顶层 skills 目录后可能需要重启。先让 Agent 只读列出此 skill 的范围与下一步，确认已加载。宿主管理策略可能禁止本地 skill，不能靠绕过策略解决。

可直接输入：

> 使用 vps-proxy-beginner。我还没买 VPS，请先检查电脑并带我开始。账号和付款我自己操作。

恢复时输入：

> 使用 vps-proxy-beginner，读取我上次的非敏感进度记录，核对实际状态后继续，不要重装。

已有节点接入新设备时输入：

> 使用 vps-proxy-beginner。我之前已按教程搭好 VPS，现在想在另一台电脑或手机上使用。请帮助我安全导入并测试已有节点，不要重装服务器。

本次交付没有在你的机器上安装 skill。安装说明依据 [Codex 官方文档](https://learn.chatgpt.com/docs/build-skills) 与 [Claude Code 官方文档](https://code.claude.com/docs/en/skills)，核验日期 2026-09-13。

## 文件与限制

- [入口](SKILL.md)：触发、权限、分阶段工作方式。
- [邮件信息与自动执行](references/input-and-automation.md)：区分 SSH、面板、节点资料，说明分阶段填写私有副本和脚本操作。
- [无真实信息的配置示例](examples/profile.example.json)、[配置脚本](scripts/vps_setup.py)：示例禁止直接部署，默认只读检查；Agent 获得本轮授权后应用。
- [已有节点接入新设备](references/add-device.md)：已有教程节点的导出、导入、兼容性和接入验收。
- [前置与选购](references/start-and-buy.md)、[服务器与节点](references/server.md)、[客户端](references/clients.md)、[验收排错](references/acceptance.md)、[维护恢复](references/maintenance.md)：执行参考。
- [来源与版本](references/sources.md)：当前组合的依据、教程差异、未确认事项。
- [文件包验收记录](VALIDATION.md)：真实检查与场景走查分开记录。

采用最小共同结构，只含 `name`、`description` YAML 字段，无插件框架或宿主专用工具绑定。可选本地收集器和 VPS 配置器使用 Python 3.9+ 标准库；VPS 还需 systemd、nft、ss、openssl，Agent 按实际系统补齐已授权依赖。仅新增设备不需要运行部署脚本。真实值保存在发布包之外，不覆盖示例；SSH 密码只在本人本地 SSH 终端输入。

已做文件静态检查和场景走查；没有购买 VPS、登录私人账号、执行远端安装、测试四平台 GUI 或进行真实联网验收。公开来源可确认格式、字段及版本依赖，不能保证某个网络、订单或设备一定可用。将来运行时需按验收门实际验证。
