# CHANGELOG — edu-keyan

## v2.0.0（2026-12-15）· P3 新技能
- 新增路由：`edu-keyan-pingshen`（评审/自评打分）、`edu-keyan-zhidao`（指导者）；路由表与 description 互斥新增两条；版本说明改为 8 技能包。

## v2.0.0（2026-12-15）· P2 逐技能补强
- 重写 `00-当代适配.md`（2025—2026 六条政策锚点）；新增 `02-角色路由.md`、`03-质量关键原则.md`、`04-模板与产物总目录.md`；路由表加"角色"行。

## v2.0.0（2026-12-15）· P0 治理 + P1 共享内容
- 清理历史嵌套目录 `edu-keyan/edu-keyan/`（旧版副本）。
- SKILL.md frontmatter 增加 `version: 2.0.0`。
- evals 归一为统一 schema（schema_version 2），原始评测文件另存 `evals/evals_v1_raw.json`。
- 新增 `references/shared/`：共享口径表、评审 rubric 库、伦理与 AI 使用协议、四川政策地图、
  术语双口径、失败案例库、模板索引、阈值表（由共享库同步，文件头 wc 标注「勿手改」）。
- SKILL.md 的 references 加载指引增加「共享资产」入口。

## v1.x（2026-09-18/19）
- darwin-skill 全量优化：补齐失败模式、检查点、反例黑名单、输出规范。
