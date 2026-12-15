# CHANGELOG — edu-keyan-xuanti

## v2.0.0（2026-12-15）· P2 逐技能补强
- 新增 `06-选题诊断评分表.md`、`07-命名迭代表与失败案例.md`；`05-选题指南与案例库.md` 增补 2026 热点清单 + 双陷阱。

## v2.0.0（2026-12-15）· P0 治理 + P1 共享内容
- 清理历史嵌套目录 `edu-keyan-xuanti/edu-keyan-xuanti/`（旧版副本）。
- SKILL.md frontmatter 增加 `version: 2.0.0`。
- evals 归一为统一 schema（schema_version 2），原始评测文件另存 `evals/evals_v1_raw.json`。
- 新增 `references/shared/`：共享口径表、评审 rubric 库、伦理与 AI 使用协议、四川政策地图、
  术语双口径、失败案例库、模板索引、阈值表（由共享库同步，文件头 wc 标注「勿手改」）。
- SKILL.md 的 references 加载指引增加「共享资产」入口。

## v1.x（2026-09-18/19）
- darwin-skill 全量优化：补齐失败模式、检查点、反例黑名单、输出规范。
