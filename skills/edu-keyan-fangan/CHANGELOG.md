# CHANGELOG — edu-keyan-fangan

## v2.0.0（2026-12-15）· P2 逐技能补强
- 新增 `12-评审视角与自评表.md`、`13-优秀申报书范例与点评.md`、`14-文献检索与引用核验.md`；`11-常用政策依据核验表.md` 增补四川政策速查；`07-操作策略具化.md` 增补分层分阶命名范式。

## v2.0.0（2026-12-15）· P0 治理 + P1 共享内容
- 清理历史嵌套目录 `edu-keyan-fangan/edu-keyan-fangan/`（旧版副本）。
- SKILL.md frontmatter 增加 `version: 2.0.0`。
- evals 归一为统一 schema（schema_version 2），原始评测文件另存 `evals/evals_v1_raw.json`。
- 新增 `references/shared/`：共享口径表、评审 rubric 库、伦理与 AI 使用协议、四川政策地图、
  术语双口径、失败案例库、模板索引、阈值表（由共享库同步，文件头 wc 标注「勿手改」）。
- SKILL.md 的 references 加载指引增加「共享资产」入口。

## v1.x（2026-09-18/19）
- darwin-skill 全量优化：补齐失败模式、检查点、反例黑名单、输出规范。
