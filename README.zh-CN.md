<div align="center">

<img src="docs/assets/necrodancer-modding-banner.svg" alt="NecroDancer Modding Skill — offline, source-grounded Agent Skill for Crypt of the NecroDancer + Synchrony" width="100%" />

# NecroDancer Modding Skill

**面向《节奏地牢》（Crypt of the NecroDancer）+ Synchrony 模组开发的离线、有据可查的 Agent Skill。**

[![游戏快照](https://img.shields.io/badge/game%20snapshot-v4.2.1--b5713-2d79c7.svg)](#快照与证据)
[![许可证](https://img.shields.io/badge/license-WTFPL-16a34a.svg)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-SKILL.md-8b5cf6.svg)](skills/necrodancer-modding/SKILL.md)

[English](README.md) · **简体中文**

</div>

---

这是一个 [Agent Skill](https://code.claude.com/docs/en/skills)：一组供 AI 编程助手在遇到《节奏地牢》或 **Synchrony** 模组开发任务时加载的指令、参考文档和辅助脚本。

它想做到的不是把一大堆文字塞给模型，而是给它一个小而清楚的路由器、一个很大但能按需检索的离线资料库、几份按任务写好的配方，以及一条严格的证据阶梯。这样它可以真的查 API、写符合当前游戏版本的 Lua、发现自己写错的地方，再到实际安装中验证。

> 打包快照：游戏 **v4.2.1-b5713**，Synchrony **4.2.1**，获取日期 **2026-12-18**。这是社区项目，不是 Brace Yourself Games 的官方产品，也不是官方支持渠道。

## 安装

仓库已经按 [**skills** CLI](https://github.com/vercel-labs/skills) 的发现规则布局，和 planning-with-files 一样一条命令安装：

~~~bash
npx skills add JagYayu/necrodancer-modding-skill
~~~

CLI 会找到唯一的 Skill（[skills/necrodancer-modding/SKILL.md](skills/necrodancer-modding/SKILL.md)），并询问要安装到哪个 agent、哪个作用域。也可以直接指定：

~~~bash
# 只装一个 Skill、当前项目、跳过确认
npx skills add JagYayu/necrodancer-modding-skill --skill necrodancer-modding -y

# 用户级安装
npx skills add JagYayu/necrodancer-modding-skill --skill necrodancer-modding -g -y

# 只看仓库里有哪些 Skill，不安装
npx skills add JagYayu/necrodancer-modding-skill --list
~~~

CLI 会复制或链接整个 Skill 目录。请保持目录结构完整：所有脚本都相对 SKILL.md 寻找自己的数据。

**手动安装。** 把整个 [skills/necrodancer-modding/](skills/necrodancer-modding/) 目录复制进你的 agent 认识的 Skill 目录即可。**DeepSeek Harness（DSH）** 可以放成：

~~~text
<你的项目>/.dsh/skills/necrodancer-modding/SKILL.md
~~~

DSH 也会扫描 `.agents/skills` 以及用户级 Skill 目录。其他 Agent Skills 宿主请使用它文档中规定的目录。

### 卸载

用 skills CLI 安装的，优先用同一 CLI 一并清理 agent 链接和锁文件：

~~~bash
npx skills remove necrodancer-modding -y
# 用户级安装加 -g
~~~

手动复制安装可用自带 helper（先预览，加 --yes 才删除）：

~~~bash
python skills/necrodancer-modding/scripts/uninstall_skill.py
python skills/necrodancer-modding/scripts/uninstall_skill.py --yes
~~~

它先验证 SKILL.md frontmatter 的 name: necrodancer-modding，并拒绝在 Skill 目录内运行时删除自己，然后删除整个 Skill 目录（连同可能存在的 local_paths.json 缓存和已下载 dump）。可用 `--root` 指定另一份副本。CLI 安装的符号链接/目录联接请交给 npx skills remove 处理，不要用这个 helper。它不会动游戏文件、存档或其他 Skill。

**环境要求。** 所有自带脚本只依赖 Python 3.10+ 标准库（实际用 Python 3.12 测试）。一页文档的查询不需要安装游戏：可选的 dump 压缩包是 GitHub Release 附件，运行一次 `source.py fetch-dump` 即可下载。如果本机有游戏，则会额外启用源版本检查、日志读取、安装辅助和实机验证。

## 这个 Skill 给 Agent 什么

- **四层离线可检索资料**，都配了仅依赖标准库的小型 CLI：
  - 清洗后的 Synchrony API 手册——**680 个页面**、**7,945 条搜索项**、**7,941 个标题分节**；
  - **10,521 条**带源码位置的 Lua 签名卡；
  - 可选完整 dump——**3,102 个文件**，约 **58.9 MB**，存在 Release zip 中，用 `source.py fetch-dump` 下载；
  - 官方认证的 NecroDancer Wiki 字典——**2,283 个页面**、**503 个别名**、**77 个分类**。
- **56 个主题的索引**：9 个游戏内容、20 个游戏机制、27 个技术概念。每个主题都有带来源引用的页面。这个索引只是路由器；每页都写清自己的证据边界和未解决的问题。
- **按任务组织的指南**：新增道具、道具有寿命周期、脚本契约、加载时机与事件、过滤器、组件、道具池、武器形状贴图、热重载、静态自检和排错。
- **默认确定性契约**：只要用户没有明确豁免，任何影响玩法的改动都必须保持帧同步多人游戏与回放行为的确定性。新增的 **desync 检查清单**（来自 yuka 2023 年实战笔记，逐条给出源码引用）涵盖遍历顺序、RNG、仅本地状态与 in-turn 写入（[synchronization.md](skills/necrodancer-modding/references/topics/technical-concepts/synchronization.md)）。
- **一份实际跑过的道具配方**（[references/new-item.md](skills/necrodancer-modding/references/new-item.md)）：从命名空间、贴图一直写到可加载的 Lua 道具和日志检查。第一版配方在真实游戏里做过挂载、注册和生成；数值效果与掉率没有逐项实测。
- **三篇长篇架构研究**：Marukyu 的官方模组 Drift（像即时制、但底层是回合动作的汽车）、HyperRando（用 schema 随机化）、RC（引擎内 UI 与网络同步讲座）。这些是**静态读码，不是 API 契约**。
- **NecroMCP 使用说明**：可选的本地单人桥接，包含暂停安全的九步循环、六个家族共 79 个 `nd_*` 工具（13 核心、27 API 家族、9 只读诊断、2 带门控 DebugCommand、21 schema/世界/菜单/原声带/Lua、7 场景/重载/追踪）、护栏和「超时不是重试信号」等限制。
- **便携路径发现**：仓库不附带任何机器专属路径。SKILL.md 的第一步就是运行：

~~~text
python "$skill/scripts/source.py" where
~~~

它会打印解析出的 **dump / mods / log / gameExe**。解析顺序是：环境变量覆盖 → 仍然有效的已保存缓存 → 自动发现。没有本地 dump 时，先运行一次 `python <skill>/scripts/source.py fetch-dump`：它从 v0.15.0 的 GitHub Release 下载 58.9 MB 的 zip 到 `data/` 并校验 SHA-256，之后源码查询离线可用。`where --write` 可以把本机路径缓存到 SKILL.md 旁边被 git 忽略的 `local_paths.json`。

## 怎么用

安装后，直接在对话里提出节奏地牢模组开发问题即可。SKILL.md 是入口；它会让 agent 先做路径发现，然后只读一个与当前任务匹配的 reference，而不是把全部资料都塞进上下文。

适合这些路由的提问例子：

- 「帮我做一个新戒指道具，拾取时显示提示文字。从 new-item 配方开始。」
- 「我写的 Lua 事件处理从来没触发。先查事件顺序、过滤器契约和实际源码再给修复建议。」
- 「确认 v4.2.1-b5713 里有没有 `itemHealOnLevelChange`，给出文档页和 Lua 行号。」
- 「这个 mod 崩溃了，报错是……。先按日志查证据，再给最小的、能验证的修改。」
- 「按脚本契约审查这份 AI 写的 mod，并列出哪些东西还没有验证。」

典型查询流程刻意保持便宜：

~~~text
source.py where                    # 解析当前机器的路径
source.py search "MySymbol"        # 搜索 Lua dump / 签名卡
docs.py search "MySymbol"          # 搜索清洗后的 API 手册
docs.py toc "MyPage"                # 看这一页有哪些标题
docs.py show "MyPage" --section "…" # 只读相关的一节
~~~

脚本在 [skills/necrodancer-modding/scripts/](skills/necrodancer-modding/scripts/)。请从实际的 `$skill` 目录运行它们；`$skill` 指包含 SKILL.md 的那个文件夹（DSH 通过 skill resource base 提供这个路径）。完整命令见 [references/start-here.md](skills/necrodancer-modding/references/start-here.md)。

## 仓库结构

~~~text
README.md, README.zh-CN.md   本页及其英文版
CHANGELOGS*.md           版本历史
LICENSE                      WTFPL（详见下面的来源说明）
skills/necrodancer-modding/  真正的 SKILL —— 只复制/安装这个目录
  SKILL.md                    给 agent 看的小型路由器（第一步是路径发现）
  references/                 15 篇顶层指南 + 56 个主题页 + 4 篇官方模组研究
  scripts/                    13 个 Python 辅助脚本（仅标准库）
  data/                       离线快照、索引、元数据与哈希
~~~

运行时 Skill **不包含**这些 README；公共项目文档放在仓库根目录。除 `data/` 下的压缩快照外，全部是文本文件。58,901,804 字节的 dump 压缩包（`necrodancer_dump_4.2.1-b5713.zip`）放在 GitHub Release 附件里，不是 git blob，这样 `npx skills add` 只需克隆一个很小的仓库；按需运行 `python scripts/source.py fetch-dump`，它会下载到 `data/` 并校验 SHA-256。不要把 `data/` 整块贴进模型上下文，用脚本查询就好。

## 文档地图

下面是 15 篇顶层运行时 reference，外加官方模组研究分类的索引。一次只读需要的那一篇。

| Reference | 用来做什么 |
|---|---|
| [start-here.md](skills/necrodancer-modding/references/start-here.md) | 每个任务都从这里开始：路径发现、查询层次、证据优先级、引用规范 |
| [topic-index.md](skills/necrodancer-modding/references/topic-index.md) | 56 个主题的路由与覆盖状态 |
| [technical-concepts.md](skills/necrodancer-modding/references/technical-concepts.md) | 27 个技术概念主题的阅读顺序 |
| [source-map.md](skills/necrodancer-modding/references/source-map.md) | 模块、组件、调用方和示例在 dump 的哪里 |
| [signature-cards.md](skills/necrodancer-modding/references/signature-cards.md) | 10,521 条 Lua 签名卡怎么用 |
| [wiki.md](skills/necrodancer-modding/references/wiki.md) | Wiki 快照命令和证据边界 |
| [official-mod-studies/index.md](skills/necrodancer-modding/references/official-mod-studies/index.md) | Drift / HyperRando / RC 三篇研究的对照与边界 |
| [new-item.md](skills/necrodancer-modding/references/new-item.md) | 首个道具的端到端配方：mod.json、Lua、贴图、道具池、安装、验证 |
| [item-lifecycle.md](skills/necrodancer-modding/references/item-lifecycle.md) | 道具种类、schema 钩子与 item 函数的生命周期 |
| [modding-walkthrough.md](skills/necrodancer-modding/references/modding-walkthrough.md) | 社区指南消化与纠错（Danizk0、DoubleStar、yuka）：handler、filter、RNG、道具池、大厅、schema 标记 |
| [weapon-template-sprites.md](skills/necrodancer-modding/references/weapon-template-sprites.md) | 用拆分模板制作自定义武器形状贴图的流程 |
| [scripting-contract.md](skills/necrodancer-modding/references/scripting-contract.md) | 加载时 vs 运行时、handler/filter 契约、ECS、命名空间与脚本加载 |
| [live-reload.md](skills/necrodancer-modding/references/live-reload.md) | 运行中修改、调试控制台、日志与持久化 |
| [necrodancer-mcp.md](skills/necrodancer-modding/references/necrodancer-mcp.md) | 可选的本地单人桥接：六个家族共 79 个 `nd_*` 工具、安全循环、护栏、卸载与范围边界 |
| [preflight.md](skills/necrodancer-modding/references/preflight.md) | settings/组件静态检查、证据等级、「验证过」到底指什么 |
| [troubleshooting.md](skills/necrodancer-modding/references/troubleshooting.md) | 报错分诊、踩坑清单、代码审查清单和验证流程 |

其余的文档是 [references/topics/](skills/necrodancer-modding/references/topics/) 下的 56 个主题页和 [references/official-mod-studies/](skills/necrodancer-modding/references/official-mod-studies/) 下的 4 个页面。

## 辅助脚本

| 脚本 | 作用 |
|---|---|
| `source.py` | 路径解析（`where`）、搜 dump（`search`）、只读一段（`show`）、列出/搜索签名卡（`sig`） |
| `docs.py` | 离线搜索和阅读清洗后的 Synchrony API 手册：`search / lookup / toc / show --section` |
| `wiki.py` | 搜索并读取官方认证的 Wiki 快照、别名、目录和分类 |
| `install_mod.py` | 校验交付目录、备份原有 mod、复制到 `mods/` 并比对哈希 |
| `tail_log.py` | 读取/跟踪正确的 NecroDancer.log 相关行 |
| `preflight_mod.py` | 启动游戏前的 settings/组件静态自检 |
| `enable_diagnostic.py` | 检查可用的启用状态存储，并检查日志里是否存在挂载记录 |
| `uninstall_skill.py` | 预览并移除这份手动安装的 Skill 目录（CLI 安装用 `npx skills remove necrodancer-modding -y`） |
| `topic_audit.py` | 校验 56 个主题的结构与元数据 |
| `sectiontext.py` | `docs.py` 与 `wiki.py` 共用的分节解析器 |
| `build_signatures.py`、`pack_dump.py`、`fetch_docs.py`、`fetch_wiki.py` | 用来生成离线快照的构建/抓取辅助工具 |

大部分 helper 不需要网络。`fetch_*` 用来从上游刷新快照；日常查询完全离线。

## 快照与证据

这个项目按严格的顺序对待证据：

1. 官方 **Synchrony API 文档**（契约：名字、字段、签名）；
2. 解包出的 **Lua 源码**（实际行为与实现细节）；
3. **真实运行游戏**（最终裁判）。

Wiki 是带日期的、经官方认证的第一手机制、剧情和术语来源；精确的 API 契约还是要以手册/Lua 为准。社区指南的消化稿和官方模组研究是线索，不是契约。每个研究页面都写明适用范围与未决问题。

关于打包快照的事实（以 `data/snapshot.json` 为准）：

- 文档快照：**680** 个规范页面、**7,945** 条搜索项、**7,941** 个标题分节，约 128 万字符。其中包含完整的 **Synchrony API Documentation Overview** 离线页。
- Lua 语料：**10,521** 条带源码位置的签名定义；压缩 dump 共 **3,102** 个文件，含脚本、渲染器、菜单、mods、数据和资源。
- Wiki 快照：**2,283** 个页面、**503** 个重定向别名、**77** 个分类、**2,354** 条分类关系。Wiki 文本保留上游署名，仍为 CC BY-SA 4.0。
- 56 个主题（9 个内容、20 个机制、27 个技术概念）每个都有带来源的页面；其中 **28** 个主题页还附有官方模组例子笔记。

**真正跑过的东西。** 第一版 worked item 在真实游戏里挂载、加载、生成过（`Ring of Embers`：贴图、提示、拾取都出现过）。之后的大规模静态/CLI 验证覆盖了链接、主题元数据、哈希、模拟其他用户环境的路径发现和 helper。此后新增的文档与代码是 **source-reviewed** 或 **静态验证**，而不是每一版都重新进游戏测过。细节和证据阶梯在 [preflight.md](skills/necrodancer-modding/references/preflight.md) 与 [troubleshooting.md](skills/necrodancer-modding/references/troubleshooting.md)。不要因为链接检查通过就宣称玩法效果已验证。

仓库不包含引擎二进制。dump 是 Lua 脚本和游戏数据，不是原生运行时。`version`、组件效果、事件顺序都必须根据所引用的页面或源码核对。不确定的地方会明说。

**可选的实机桥接。** [references/necrodancer-mcp.md](skills/necrodancer-modding/references/necrodancer-mcp.md) 记录了 **NecroMCP v1.0.1**：79 个 `nd_*` 工具（13 个核心运行控制、27 个 API 家族、9 个只读诊断、2 个带门控 DebugCommand、21 个 schema/世界/菜单/原声带/Lua 和 7 个场景/重载/事件追踪工具）、动态 radius 与 include 裁剪视图、11 个具名动作 token 加 `action_id`、`nd_menu_action` 与 ⚠ `nd_run_lua`，以及清理它的 mod/mailbox 和本 Skill 的卸载 helper。79 个工具都有源码/契约覆盖；v0.4–v0.7 的新增项在暂停的本地单人局中实机测试并经过修复；27 个 API 家族工具仍只有源码/单元/合成检查，激活中的 profiler/replay 分支仍未被观察。它仍是可选的本地单人配套，需要手动从大厅开始，并有 15 个模块的运行白名单前提；只装这个 Skill 也完全能用。

## 参与贡献与反馈

- 发现 API 名字写错、缺字段、引用失效或配方有问题？请开 issue，给出**确切的文件和行号**、页面/小节、游戏版本，最好再附上证明它的文档或 Lua 源码。
- 欢迎修正、新参考、独立 skill 与 PR，先看 [CONTRIBUTING.zh-CN.md](CONTRIBUTING.zh-CN.md)。证据标签要保持诚实：有日志/截图才写 `game-observed`；有引用的写 `source-reviewed`；未经验证的主张写 `user-reported-unverified`。
- 不要把引擎猜测或模型记忆当成事实。不要把大段文档贴进上下文文件——给出正确数据层的指针即可。
- 新增系统知识时，优先补已有的主题页，而不是另开顶层文件。若确实新增顶层 reference，请同步更新 SKILL.md 的路由和快照元数据。

## 许可证与来源

本仓库原创的代码与文档采用 **WTFPL**（[LICENSE](LICENSE)）。内嵌快照是对第三方材料的整理或引用，并保留上游出处：Synchrony API 文档、解包的游戏脚本/模组数据，以及官方认证的 NecroDancer Wiki（CC BY-SA 4.0，来源、日期与哈希见 `data/snapshot.json`）。这些上游文本与游戏资源不声称为原创内容；相关产品名归各自所有者。

版本历史见 [CHANGELOGS.zh-CN.md](CHANGELOGS.zh-CN.md)。