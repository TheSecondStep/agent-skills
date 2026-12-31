# 从来源到离线页

脚本路径相对本 Skill 根目录。示例用 Git Bash，将 S 设为实际安装目录。执行环境需要 Python 3.10+。YAML 读取用 PyYAML，CSS 读取和浏览器检查用 Python Playwright 与可用的 Chrome、Chromium 或 Edge。优先用现有环境，缺少依赖时可以手工准备 JSON 或使用其他浏览器工具完成相同验证。

## 提取候选清单

每次生成都先读规范和实现。以下命令按情况任选其一，路径按目标修改。输出用当前项目的独立子目录。

```bash
S="${CODEX_HOME:-$HOME/.codex}/skills/design-system-page"
python -B -X utf8 "$S/scripts/showcase.py" extract DESIGN.md -o design-system/inventory.json
python -B -X utf8 "$S/scripts/showcase.py" extract web/DESIGN.md --css web/src/tokens.css -o design-system/inventory.json
python -B -X utf8 "$S/scripts/showcase.py" extract --css src/theme.css --selector ':root' -o design-system/inventory.json
```

- 结构化头按 YAML 读取，嵌套对象展开为点路径，CSS 自定义属性保留原名。脚本对组别的推断仅供起步。剔除无关元数据，检查同义变量、非 UI 设置、字体、阴影和透明色。组件配方与基础变量分开说明。
- CSS 只读取与 --selector 完全匹配的顶层选择器，可重复 --css 按指定文件顺序收集。同名声明采用后读到的值，documented 保留文档里不同的快照。此操作不执行项目 JS，不展开 @import、媒体查询、嵌套规则、预处理器或完整层叠。不同主题分别采集，不混用。复杂情况用实际页面的 getComputedStyle 核实。
- 纯文字、Markdown 表格、Tailwind、主题 JS 或未识别结构需要手工映射。没有 DESIGN.md 可以仅用 --css 或直接写模型。源文档只作设计依据，不能把其中的任意脚本或外部请求插入产物。
- 把清单整理为 model.json，更新既有页面时重新提取临时清单，保留已有映射和定制逻辑。先检查差异再刷新产物。不要覆盖人工维护文件。

## 模型

以抽取结果为底，补充以下字段。所有 ID 指向 tokens 的键，示例只解释结构。内容换成本项目实际数据。

```json
{
  "name": "山林书店",
  "intro": "从书目索引到选书清单，预览店内检索体验。",
  "source": "从实现提取 · theme.css",
  "mark": "山",
  "tokens": {
    "--paper": ["color","#f7f5ef"], "--card": ["color","#ffffff"],
    "--ink": ["color","#242821"], "--note": ["color","#536052"],
    "--leaf": ["color","#24513a"], "--line": ["color","#d3d8cd"],
    "--body": ["type","16px"], "--curve": ["radius","0px"],
    "--gutter": ["space","24px"], "--brand": ["color","var(--leaf)"]
  },
  "roles": {
    "canvas":"--paper","surface":"--card","ink":"--ink","muted":"--note",
    "line":"--line","primary":"--brand","onPrimary":"--card",
    "radius":"--curve","card":"--curve","size":"--body"
  },
  "usage":{"--gutter":"书目分组","--curve":"列表与操作"},
  "ramps":[["品牌",["--leaf","--note"]],["纸张与墨色",["--paper","--card","--line","--ink"]]],
  "pairs":[["纸面说明","--paper","--note"]],
  "types":[["正文","按作者和主题浏览馆藏。","--body"]],
  "scene":{"title":"书目索引","action":"加入书单","items":[["树木志","自然","分辨山林中的常见树种。"],["野花图谱","植物","按花期和地域检索。"]]}
}
```

- tokens 的值为 [组别, 原始字符串]。组别 color、type、space、radius、shadow、motion 控制展示，其他组进入索引。使用可渲染的 CSS 值。解析器处理简单 var(--name) 和 {colors.primary} 引用，指向整个对象的配方保留引用。复杂表达式、通道值、渐变和需要运行时求值的变量按项目情况补充解析或自建组件，不把非纯色归入纯色色块。变量缺失或循环时回到来源核对。
- roles 前七项 canvas、surface、ink、muted、primary、onPrimary、line 是模板需要的映射。可选 radius、card（面板圆角）、font、size、pad、hover、active、danger、focus。没有可证实的角色时可复用已有值并说明是展示用映射，或定制模板。不得把模板自带的视觉默认值算作项目变量。
- types 行依次为用途、示例、字号 ID、字重 ID、行高 ID、字体族 ID、字距 ID。可省略后三者及字重，中间空位填空字符串。ramps 是总览色条。pairs 为额外的 [用途, 背景 ID, 前景 ID]。usage 为用途表。
- 在 usage 中填写规则或实现已证实的用途，例如 `{"rounded.sm":"主按钮","components.nav-link.rounded":"侧栏导航"}`。保留两个变量和原始引用。模板在展示层对每个主题重新归组，组件变量不会重复占用同值样本的位置。色板可展开同值变量，语义配对独立展示。更新旧项目本地模板时也同步检查分组逻辑，勿覆盖项目定制样式。
- 确认有多个主题再提供 baseTheme 和 themes。例 `"baseTheme":"浅色","themes":[{"name":"深色","scheme":"dark","values":{"--paper":"#101412","--ink":"#f6fff7"}}]`。values 是原始值的增量，需补齐真实差异，引用按主题重新计算。默认深色时用顶层 scheme 设置 dark。没有第二套主题不要假造。
- scene.items 为 [名称, 分类, 说明] 列表。内置模板提供检索、选择、表单和本地反馈。按实际产品改造模板中的 components()、场景、首屏和样例控件。与项目无关的通用建议须替换或标注。模板通过 textContent 呈现外部数据，保留这一边界。

## 生成与验证

```bash
python -B -X utf8 "$S/scripts/showcase.py" build design-system/model.json -o design-system/index.html
python -B -X utf8 "$S/scripts/check_page.py" design-system/index.html --widths 1440 390 --screens ./preview-check
```

需要定制时将 assets/page.html 复制到当前输出目录作为源模板，保留单个 @@MODEL@@ 标记，build 时传 --template 路径。仅对已确认属于本次更新的生成产物加 --replace。模板是离线单文件，不依赖 CDN。要编译真实组件可直接用项目构建器并复用变量清单与验收要求。

check_page.py 对自建页检查宽度、锚点、内容与控制台并生成截图。对内置模板还会走切换、下载比对、检索、弹窗、场景流程。若重新组织模板，按新选择器更新项目内测试。查看完整截图、配色风险与待测项，尤其关注小屏、固定表头、字体回退和低对比度。
