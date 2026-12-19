# 贡献指南

[English](CONTRIBUTING.md) · **简体中文**

感谢你帮助让 AI 参与的 NecroDancer 模组开发更准确。这是一个文档 + 数据型 Skill，所以最有价值的贡献通常不是更多篇幅，而是**带来源的精确修正**。

## 报告问题

开 issue 时请写：

- 确切的文件路径与行号或小节，例如 `skills/necrodancer-modding/references/topics/items.md` `某个标题`；
- 游戏 / Synchrony 版本（本快照为 v4.2.1-b5713）；
- 你预期的行为，以及手册、Lua 源码或实际运行显示了什么；
- 如果是实机结果，请给日志行、截图或最小复现。

一个 issue 可以包含多条主张；请用编号列表分开，方便逐条核对。

## Pull Request

- **改对 owner 文件。** 先读 SKILL.md，再读对应 reference。优先扩展现有章节，而不是再建一个顶层文件。系统知识属于 topic 页面。
- **不要编造 API 名字。** 给出文档页面/小节和 Lua 路径行号。若没有核实，请标为 `user-reported-unverified`。
- **证据标签要诚实：** `game-observed` 需要日志、截图或可复现的运行；`source-reviewed` 需要引用；链接检查通过不等于玩法验证通过。
- **不要把大段文档或原始 dump 贴进 Markdown。** 给正确数据层加定位，用脚本查询。
- **不要提交机器路径** 或 `local_paths.json`。用 `python "$skill/scripts/source.py" where` 做路径发现。
- **语言：** reference 文档以英文为工作语言；面向公众的 README 与贡献文档尽量提供简体中文版本。
- 除非同时更新 `data/snapshot.json`（计数、哈希、日期）及来源说明，否则不要改快照压缩包。

## 新 Skill 与较大的贡献

欢迎在本仓库新增独立 skill：放在 `skills/<kebab-case-name>/SKILL.md`，自带需要的 references 与 scripts。请写清它何时应被加载、针对哪些游戏/Synchrony 版本、证据来自哪里，以及明确不覆盖什么。同时把它加入中英文 README 的文档地图；条件允许的话，提供中英双语版本。

请让现有 skill 保持聚焦。通用的 NecroDancer 知识应补到它现有的 topic 页面，而不是再复制一个 skill。较大的改动或新 skill 在文字打磨前，也欢迎先开 issue 或 draft PR，说明任务、来源和验证方法。

## 开 PR 前的检查

在仓库根目录运行：

~~~bash
python skills/necrodancer-modding/scripts/topic_audit.py
python skills/necrodancer-modding/scripts/source.py where
~~~

若改了主题地图，还要确认 56 个页面仍在，并且每页 frontmatter 与 `data/topic_map.json` 一致。检查你新加的每条相对链接。私有维护者的完整验证工具不会随这个 Skill 发布；上述公开检查只是底线，不代表全部验证。

如果新增顶层 reference，请同时更新：

1. `skills/necrodancer-modding/SKILL.md` 的任务路由（只加一行，不要堆细节）；
2. `README.md` 与 `README.zh-CN.md` 的文档地图；
3. 若快照有变，更新 `data/snapshot.json` 的计数/哈希。

## 风格

页面要方便浏览：一段只讲一个主题，命令放在 fenced code block，引用写成 path:line，未决问题明确列出。不要把未知的推测写成确定的结论来让页面看起来完整。

贡献即表示你的原创部分按仓库的 WTFPL 许可证发布；引用的上游材料保留各自署名（见 README 的「许可证与来源」）。