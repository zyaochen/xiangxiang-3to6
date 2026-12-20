# `data/` — 想想 3–6 岁成长手账结构化知识底座（SSOT）

本目录由 [`tools/sync_data.py`](../tools/sync_data.py) 从 `book/` 自动提取并经 CI 校验（`python3 tools/sync_data.py --check`），确保**电子书、PWA 游乐场、以及未来任何 AI 伴学助手共享同一份结构化数据**。

| 文件 | 内容 | 多模态演进槽位 |
|---|---|---|
| `curriculum.json` | 12 季度（Q01–Q12，30–66 个月）跨学科能力树与互链图谱 | 驱动游乐场「月龄自适应成长雷达」与 AI 周计划 |
| `vocab_600.json` | 全书 W001–W600 分级英语核心词（音标、例句、亲子动作、所属季度） | `assets.audio_url` · `assets.illust_url` |
| `math_drills.json` | 新加坡 CPA 数学结构化题库（STAR-30 ~ 33） | 供 AI 数学拆解副驾按题号精准调用 |
| `stories.json` | 82 个完整童话神话睡前故事 + 每篇 2 幅手绘 SVG（共 164 幅） | `assets.audio_url`（爸妈语音版）· `assets.ai_illust_urls`（绘本高清图） |
| `profile_schema.json` | **仅存本机/私密备份**的个人成长档案格式规范 | 严禁把真实生日、照片、声音样本或私人日记提交至公开仓 |
