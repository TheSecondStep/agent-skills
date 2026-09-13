# 来源、版本与重要差异

核验日期：**2026-09-13（Asia/Shanghai）**。本记录是文档/源码核验，未经真实 VPS 与四平台端到端测试。使用公开网页正文、上游源码和发布元数据；未观看视频画面。查阅缓存不随安装包分发，包内只保留简要结论和原始链接。

后续范围更新：支持用户自行参考教程搭建的个人节点接入新设备，见 [新增设备流程](add-device.md)。这一入口复用已有协议/参数，不把下列新机版本组合当作强制升级要求；只复用客户端获取、配置和验收资料。此次更新属于流程编辑与静态场景走查，没有新增真实设备验证或刷新上游版本核验日期。

## 格式与来源起点

| 来源 | 读到的内容与用途 |
|---|---|
| [Codex Build skills](https://learn.chatgpt.com/docs/build-skills) | 已读取正文；SKILL.md、name/description、引用按需加载、`.agents/skills`、个人/项目目录和调用方式；旧 developers 地址重定向到此页 |
| [Claude Code skills](https://code.claude.com/docs/en/skills) | 已读取现有本地抓取正文；`.claude/skills`、斜线调用、首行 frontmatter、动态发现；采用最小共同字段，不依赖 Claude 专有参数 |
| [Agent Skills 规范](https://agentskills.io/specification) | name 为 1–64 字符、小写字母数字连字符、不得首尾或连续连字符、与目录名一致；description 非空且不超过 1024 字符 |
| [教程代码页](https://bulianglin.com/g/node/) | 已读取本地抓取正文，页面修改日期显示 2026-08-03；复核 S-UI 1.2.2、v2rayN 7.12.7、NekoBox 1.3.9 的绑定链接 |
| [视频](https://www.youtube.com/watch?v=MgtOAVOXBWo) | 只读用户提供的自动转写及教程嵌入标题，未看画面；沿 00:00 选购、04:20 搭建、09:28 客户端、13:55 迁移组织流程 |

转写文件在创建时于用户工作区的 `skill-creation-brief/video-transcript.txt` 找到并全文读取（附件目录仅有提示词）。转写存在错词和残缺协议名；可执行命令均另查源码/文档，不由转写猜出。未把原转写或第三方全文放进发布包。

## 本包采用的组合

这是一套**文档级兼容基线**，不是跨版本联调认证。服务端与客户端以协议交换流量，不要求内部 core 版本完全相同；却不能假设不同版本的 JSON 配置可直接互换。

| 层 | 本包选择 | 依据与保留门槛 |
|---|---|---|
| VPS 系统 | 实际检测 Debian 12/13、Ubuntu 22.04/24.04、Rocky 9，amd64/systemd | 上游安装器有 apt 和 rocky/yum 分支；本包做保守版本矩阵，参见 input-and-automation.md。[Debian bookworm](https://www.debian.org/releases/bookworm/) 的 LTS 信息仅适用于 Debian 12，不用它推断其他系统兼容；未做发行版实机认证 |
| 面板/core | S-UI v1.6.0 / 内置 sing-box 1.14.0 | [Release](https://github.com/alireza0/s-ui/releases/tag/v1.6.0) 与 [同 tag go.mod](https://raw.githubusercontent.com/alireza0/s-ui/v1.6.0/go.mod) 一致；release 说明有首次配置迁移，回滚须数据库与程序匹配 |
| Windows/macOS | v2rayN 7.24.9 及其匹配原版 core | [Release](https://github.com/2dust/v2rayN/releases/tag/7.24.9) 包含下载器安全修复；[7.24.9 出站生成源码](https://raw.githubusercontent.com/2dust/v2rayN/7.24.9/v2rayN/ServiceLib/Services/CoreConfig/Singbox/SingboxOutboundService.cs) 有 TUIC、Vision、Reality、标准 TLS 字段映射 |
| Android | NekoBox 1.4.2 / sing-box 1.12.19-neko-1 | [Release](https://github.com/MatsuriDayo/NekoBoxForAndroid/releases/tag/1.4.2) 明确 core 版本；[构建 Helpers.kt](https://raw.githubusercontent.com/MatsuriDayo/NekoBoxForAndroid/1.4.2/buildSrc/src/main/kotlin/Helpers.kt) minSdk=21；不是 SagerNet 官方发行客户端 |
| iPhone/适用 Mac | Shadowrocket 2.2.92（实际商店版本再核对） | [美区 App Store](https://apps.apple.com/us/app/shadowrocket/id932747118) 列 2.99 美元、iOS 13+、macOS 10.15+，更新记录有 VLESS Vision/TUIC；CPU 限制与地区实际获取尚须设备商店核验 |
| 主/备用协议 | VLESS Reality Vision / TUIC v5 标准 TLS | [VLESS 入站](https://sing-box.sagernet.org/configuration/inbound/vless/)、[TUIC 入站](https://sing-box.sagernet.org/configuration/inbound/tuic/)、[TUIC 出站](https://sing-box.sagernet.org/configuration/outbound/tuic/)、[TLS/Reality](https://sing-box.sagernet.org/configuration/shared/tls/) 字段核对；避免新协议扩展和整份新配置跨版本导入 |

**桌面 core 的限制：** [该 tag 打包工作流](https://raw.githubusercontent.com/2dust/v2rayN/7.24.9/.github/workflows/package-zip.yml) 从 core-bin 的可变 master 分支获取包，不能仅凭应用 tag 推断出唯一 core 版本。本次没有下载/执行桌面安装包，故不编造 core 精确版本。实际部署必须记录发布附件摘要、解包后的 core 版本并验证生成配置与主备请求，形成该次真正锁定的组合；未做前只可称文档级基线。Shadowrocket 的闭源实现也不能仅凭商店更新说明保证此组端到端兼容。

## 安装器审查

已全文读取 [作者安装器](https://raw.githubusercontent.com/bulianglin/demo/main/s-ui-install.sh) 的本地抓取、[上游 v1.6.0 安装器](https://raw.githubusercontent.com/alireza0/s-ui/v1.6.0/install.sh)，并核对 [服务单元](https://raw.githubusercontent.com/alireza0/s-ui/v1.6.0/s-ui.service)、[命令入口](https://raw.githubusercontent.com/alireza0/s-ui/v1.6.0/cmd/cmd.go)、[设置命令](https://raw.githubusercontent.com/alireza0/s-ui/v1.6.0/cmd/setting.go)、[管理员命令](https://raw.githubusercontent.com/alireza0/s-ui/v1.6.0/cmd/admin.go)、[数据库目录配置](https://raw.githubusercontent.com/alireza0/s-ui/v1.6.0/config/config.go)。

两安装器都有跳过 TLS 校验的 wget 下载；还会安装依赖、覆盖 `/usr/local/s-ui`、安装菜单和服务、迁移数据库、可能删除旧 core 并启动自启动。作者脚本的发布包指向作者自己的仓库，而不是 alireza0 上游。**本包不执行这些脚本**，由随包脚本校验上游固定发布资源后安装新机文件、使用已认证回环 API 配置。未宣称完整审计所有二进制或第三方依赖。

自动化补充核验：读取 [API 文档](https://github.com/alireza0/s-ui/wiki/API-Documentation)、[配置对象](https://github.com/alireza0/s-ui/wiki/Configuration-Objects) 和 v1.6.0 的 [API 路由](https://raw.githubusercontent.com/alireza0/s-ui/v1.6.0/api/apiHandler.go)、[请求实现](https://raw.githubusercontent.com/alireza0/s-ui/v1.6.0/api/apiService.go)、[对象保存](https://raw.githubusercontent.com/alireza0/s-ui/v1.6.0/service/config.go)、[密钥生成](https://raw.githubusercontent.com/alireza0/s-ui/v1.6.0/service/server.go)。脚本仅使用本机回环的认证前端会话，不绕过认证、不将该接口当通用公网 API；检查 HTTP 200 中的 success 字段。特别核对 users 的 obj 是数组，inbounds/clients/tls 的 obj 是对应键的对象，不能混用。

读取 [Rocky firewalld 官方说明](https://docs.rockylinux.org/guides/security/firewalld-beginners/)，因此保留 firewalld/SELinux 并由 Agent 识别现有 zone/规则，不把 Debian UFW 命令套到 Rocky。新增系统矩阵是本包工程适配，隔离测试只证明识别/拒绝分支和程序控制流程，不是这些系统的实际运行保证。

官方 [GitHub Release API](https://api.github.com/repos/alireza0/s-ui/releases/tags/v1.6.0) 实际返回 amd64 资源 `s-ui-linux-amd64.tar.gz` 的 digest：

```text
sha256:60dbad71f31121ec4705470e4671cb93d30b3bb2e619884816c75388d386eb76
```

这是读取到的发布元数据，**没有实际下载该二进制并做摘要匹配**，也不是作者独立签名。运行时需现场比较，摘要变化先停下调查。上游 CLI 已核实 `-v`、`migrate`、`setting`、`backup -output`；没有根据的 `sui check`/监听 CLI 参数不写入步骤。

## 客户端、权限、证书

- [v2rayN README](https://github.com/2dust/v2rayN) 和 [资源说明](https://github.com/2dust/v2rayN/wiki/Release-files-introduction)：Windows/macOS 架构包、最低系统说明与 GPG 校验；7.24.9 修复旧下载器风险，不沿教程倒退旧版；Xray 移除 allowInsecure 不表示所有其他 core 相同行为。
- [NekoBox README](https://github.com/MatsuriDayo/NekoBoxForAndroid)：明确 Play 同名版本已受第三方控制，不从它获取原版。最初尝试 `app/build.gradle` 返回 404，后核对实际 `app/build.gradle.kts` 和 `Helpers.kt`，不把失败路径当依据。
- [Apple 地区规则](https://support.apple.com/en-us/118283)：更改地区前需处理余额/订阅等，不提供共享账号路线。[sing-box Apple 官方页](https://sing-box.sagernet.org/clients/apple/) 当前写有商店更新受阻、非中国大陆账号要求及 TestFlight 赞助限制，不作为无条件替代。
- [Microsoft OpenSSH](https://learn.microsoft.com/en-us/windows-server/administration/openssh/openssh_install_firstuse)：核验 Windows OpenSSH Client 可选功能命令，不安装 OpenSSH Server。
- [Certbot 使用说明](https://eff-certbot.readthedocs.io/en/stable/using.html)：standalone 使用 HTTP-01/80；手工 DNS-01 没有自动续期保证。客户端正常核验自有域名证书；不全局信任自签根证书。默认手动维护，不自动建立任务。

## 供应商核验

- [推荐入口](https://d.m123.org/)：推广表列视频同款 169.99 美元/年，提示不再提供优惠码。
- [入口同款购买链接](https://dd.m123.org/aff.php?aff=68569&pid=87)：本次抓取跳转 `bwh89.net`，列 BandwagonHost 的 SPECIAL 20G KVM PROMO V5 CN2 GIA ECOMMERCE，49.99/季、89.99/半年、169.99/年，1000 GB/月，含机房迁移宣传。未提交订单、未登录，也未证明最终库存/税费/模板。
- [官方条款](https://bandwagonhost.com/terms-of-service.php)：退款受新单时限、流量、账户和 IP 等条件约束；退款有删除数据的后果；黑名单 IP 对迁移可能有限制。
- [官方流量说明](https://bandwagonhost.com/kb.php?action=displayarticle&id=20)：当期页面写超额暂停、不收超额费用。**进出流量计费口径、套餐迁移倍率/消耗和具体重置日未从这些页面确认**，必须订单/控制台复核。
- [官方续费说明](https://bandwagonhost.com/kb.php?action=displayarticle&id=21)：写明不主动扣信用卡/PayPal，但账户余额可能支付续费发票；关闭续费与删除软件不同。实际日期读用户账单，不套用视频时间。
- [官方支持范围](https://bandwagonhost.com/kb.php?action=displayarticle&id=12)：服务为自管理，通常不代配应用；不把作者邮件支持当供应商 SLA。

## 与视频的重要差异

| 视频线索 | 本包处理及原因 |
|---|---|
| 作者远程脚本 + S-UI 1.2.2 | 改为上游固定版本资源和已审查随包配置器；自动检测系统，下载校验后执行，避免跳过校验和不必要覆盖 |
| 指定旧 v2rayN/NekoBox | 使用已核验的新发布基线，并记录实际 core；不为追最新随意混装 |
| TUIC 自签 + 允许不安全 | 默认自有域名/公共 CA/正常验证；增加域名条件和手动证书维护。不可行则明确备用阻塞 |
| 首次直接 yes、失败重来 | 独立核验 SSH 指纹、分层最小修复、中断状态恢复 |
| 面板地址改回公网维护 | 始终使用回环 SSH 隧道；管理/订阅不公网开放 |
| 有延迟即成功 | 服务、每台设备主备真实请求、出口/DNS/双栈范围、关闭恢复一起验收 |
| 注册资料可随意、旧退款/迁移承诺 | 真实注册、本人付款、阅读当期订单条款；不保证免费无限迁移或退款 |
| 所有 Mac 或 iPhone 获取视为简单 | 区分 CPU、系统、账号地区、费用；替代也设获取门槛 |

## 尚未验证

未看视频画面；未登录供应商/Apple 私人账户；未测库存、付款、真实系统模板/迁移资格；未执行 S-UI、证书申请或防火墙改动；未下载校验客户端实际二进制；未测试四平台 GUI、Reality 目标、TUIC 互通、DNS/IPv6、性能、重启或备份恢复。公开资料中的可变条件在实际运行时复核；阻塞时准确保存状态，不编造通过结果。
