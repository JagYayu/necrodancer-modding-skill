## 1.0.1 — 2026-12-19

- 为 Skill 增加了卸载路径：`scripts/uninstall_skill.py`（默认预览，`--yes`、`--root`、`--json`）会验证 frontmatter 的 `necrodancer-modding` 名称，拒绝在当前目录位于目标 Skill 内时运行，并删除整个 Skill 目录。README 指引 CLI 安装用 `npx skills remove necrodancer-modding -y`（用户级加 `-g`）。
- 修正了 README 里过时的 NecroMCP 工具数（50/51 → 六个家族共 79 个），写明 v1.0.1 的 109 个测试、卸载 helper 与 15 模块白名单边界，并在 NecroMCP 参考中增加简明的卸载章节。
- 快照更新为 NecroMCP v1.0.1；参考页大小与 SHA-256 已刷新；工具定义未变。

## 1.0.0 — 2026-12-19

- NecroMCP 参考与快照更新到 v1.0.0。工具无变化：仍为 79 个 `nd_*` 工具、104 个测试、66 行 main.lua + 18 个惰性模块。
- **运行权限更正：** 4.2.1 默认白名单不足以保证 NecroMCP 可用。NecroMCP 参考、Lua 主题、故障排查表与 SKILL 路由加入了 15 个模块的白名单审计、`scriptBlacklist` 优先规则、实测机使用通配符配置的说明，以及 `std.getfenv`/`core.StandardLibrary` 的解释。同一天也修正了公开 README、agent playbook 和工具参考。

# 变更日志

[English](CHANGELOGS.md) · **简体中文**

本仓库是 NecroDancer Modding Skill 的公开 GitHub 分发。实际运行的 Skill 在 [skills/necrodancer-modding/](skills/necrodancer-modding/)；这里记录整个 Skill 及其证据基础的版本变化。

## 0.21.0 — 2026-12-19

- NecroMCP 参考与快照更新到 v0.7.0：79 个 `nd_*` 工具（13 核心 + 27 API 家族 + 9 只读诊断 + 2 带门控 DebugCommand + 21 schema/世界/菜单/原声带/Lua + 7 场景/重载/事件追踪），104 个测试，66 行 main.lua + 18 个惰性模块（19 个 Lua 文件）。
- 增补枚举 accepted_names/preview_values、事件处理器 mod 过滤、场景 spawn/goto_level/select_character/time_scale（后者只改大厅下一局选择）、nd_reload_mod 与加载报告、有界 nd_trace_events。实机证据包括 getfenv 修复后的一次自热重载成功，以及 trace 的 start/read/since_seq/limit/clear/stop；边界仍是省略 events 的全事件追踪、激活的 profiler/replay 和罕见错误。
- 当时的 v0.6.0 新增了 21 个 schema/世界/菜单/原声带/Lua 工具、99 个测试，共 72 个工具。

## 0.20.0 — 2026-12-19

- NecroMCP 参考与快照更新到 v0.6.0：新增 21 个 schema/世界/菜单/原声带/Lua 工具（共 72 个）、99 个测试、59 行 main + 15 个惰性模块。参考记录了 run_lua 标准库环境、loadedScripts 枚举发现、以及默认 get_entity 改快（只列组件名；component/include_fields 才读字段）等实机修复。

## 0.19.0 — 2026-12-19

- NecroMCP 参考与快照更新到 v0.5.0：51 个 `nd_*` 工具（13 核心 + 27 API 家族 + 9 只读诊断 + 2 个带门控的 DebugCommand 工具）、11 个具名 `nd_act` token（独立炸弹工具已移除）、可变范围且可裁剪的 `nd_get_view`、91 个测试。实机证据覆盖 view 选项、节拍窗口内的 right 移动与 bomb、一次修复后的 48 个内置命令列表、print 输出与未知命令错误；其他动作 token 只验证到 accepted。
- 仓库语言文件统一为 `README.zh-CN.md`、`CONTRIBUTING.zh-CN.md`、根目录 `CHANGELOGS.md`/`CHANGELOGS.zh-CN.md`；README 去掉版本徽章并加入 banner/mark 资产。

## 0.18.0 — 2026-12-19

- NecroMCP 文档与接口参考更新到 v0.4.0：50 个 `nd_*` 工具（14 个核心 + 27 个 API 家族 + 9 个只读诊断），87 个单元测试。9 个诊断都在本地单人暂停实机中调用过，并经过两轮实测→修复；profiler 当时为空（性能日志关闭）、回放未激活。27 个 API 家族工具仍只有源码/单测/合成检查。
- 新增诊断：`nd_get_debug_state`、`nd_get_performance`、`nd_get_profiler`、`nd_get_state_control`、`nd_get_window_state`、`nd_get_input_state`、`nd_get_sync_state`、`nd_get_replay_state`、`nd_read_log_tail`。
- 新增 `docs/v04-tool-families.md`（及中文镜像），更新协议增补、agent playbook、快照页哈希/字节数与网关文档；SKILL.md 路由改为 50 个 `nd_*` 工具。

## 0.17.0 — 2026-12-19

- NecroMCP 文档与接口参考更新到 v0.3.0：41 个 `nd_*` 工具（14 个核心 + 27 个 API 家族工具），包括破坏性的前缀重命名和新增的源码审阅家族。只有核心工具做过实机验证。
- 优化仅用标准库的 Python 查询辅助脚本（延迟加载网络/归档依赖、预计算文档搜索文本、加快 dump 文件枚举、减少 wiki 搜索中的分配）；命令行输出与索引保持不变。
- 同步 v0.3.0 接口面的配套参考、快照哈希与链接。

## 0.16.0 — 2026-12-19

- 加入**默认确定性契约**：除非用户明确豁免，否则任何影响玩法的改动都必须保持帧同步多人游戏与回放行为的确定性。
- 加入从 yuka 2023-04-29 实战笔记提炼的、带源码引用的 **desync 检查清单**；她的社区指南（Glowy Skeleton、schema/filter 标记、`customAnimation`、回合处理、调试说明）也已并入社区指南消化稿，并更新了快照来源与哈希。
- 明确贡献政策：本 Skill 仓库欢迎修正、新参考、独立新 skill 与 PR；NecroMCP 独立维护，不接受 PR。
- 本快照的文档已重新核对和验证。

## 0.15.0 — 2026-12-18

- 新增面向 Agent 的 references/necrodancer-mcp.md：已验收的 NecroMCP v0.2.0 接口（14 个工具）、暂停安全循环、失败处理、架构与范围限制；同时补上 SKILL.md 路由与快照元数据。
- 公开仓库重新布局：运行时 Skill 移到 skills/necrodancer-modding/，新增中英文详细 README、许可证、变更日志与贡献指南。
- 此快照最后一次验证结果：工作区 79 个 Markdown 文件、Skill 内 77 个 Markdown 文件、773 条链接、0 条断链；13 个 Python 脚本可解析；description 491/500 字符；56 个主题全部有内容。

## 0.14.0 — 2026-12-18

- 路径优先：SKILL.md 的第一条命令是 source.py where；仓库不附带机器专属路径。
- 把只给维护者的手册从运行时 Skill 移到私有项目的 AGENTS.md。
- 新增官方开发者 Marukyu 的 Drift、HyperRando、RC 三篇模组研究；28 个主题页加入官方模组例子笔记。

## 0.13.0 — 2026-12-18

- source.py 增加本机路径自动发现：环境变量覆盖 → 已保存缓存 → 自动发现（用户数据目录、Steam 库、appmanifest_247080.acf、游戏 exe 和 log）。
- 移除被版本控制的 local_paths.json；`where --write` 现在写到被 git 忽略的缓存。

## 0.12.0 — 2026-12-18

- 新增 reference 分类索引和第一个 git 仓库快照。
- 明确规则：先扩展现有文档的 owner，再考虑新建文件。

## 0.11.0 — 2026-12-18

- 接入 Aftertone 的实机反馈：settings/组件坑、代码模板、preflight_mod.py 和 enable_diagnostic.py。
- 为已知坏样本增加静态校验。

## 0.10.0 及更早 — 2026-12-18

- 完成来自 Wiki 分类的 56 个主题地图（全部有带来源的页面）。
- 加入官方认证的 Wiki 全站快照（2,283 页）、分类索引、分节查询和两篇社区指南消化。
- 建立四层离线资料查询、路径 helper、道具配方，以及文件系统 Skill 布局。

> 文档增加后数字会变化；权威的快照元数据在 [skills/necrodancer-modding/data/snapshot.json](skills/necrodancer-modding/data/snapshot.json)。