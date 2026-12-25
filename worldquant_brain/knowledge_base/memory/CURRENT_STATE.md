# 当前研究状态

> AI启动时首先读取此文件，了解当前研究进展
> 最后更新：2026-12-25（架构清理 + 认知闭环打通 + ai_news_scores 晚间批次归档）

## 🛠️ 框架整理与闭环打通（2026-12-25）

1. **离线分析库合并**：合并根目录 `data/field_analysis.db`（84 条）与 `worldquant_brain/data/field_analysis.db`（61 条）→ 统一至 `worldquant_brain/data/field_analysis.db`（共 **134 条**，找回 73 条遗漏记录），移除根目录冗余 `data/` 与 5 个过期 `__pycache__` 目录。
2. **配置漂移修复**：`worldquant_brain/config/mcp_config.json` 中 `skills_dir` 更新为 `.agents/skills`；`cognitive_loop.py` 结果文件从 `/tmp` 迁入 `worldquant_brain/state/_runtime/`；清理 `backtest_runner.py` 过期 SQLite 注释。
3. **认知闭环全面落盘**：
   - `UnifiedKnowledgeStore.record_experiment()` 同步写入 `state/experiments.json` 与 `knowledge_events.json`（修复 `strategy_effectiveness` 长期为空的问题）。
   - `CognitiveLoop.reflect()` 自动接入信号灯评估，并将每轮结果写入 `state/research_ledger.json` 与 `state/failure_log.json`；`perceive()` 新增 `ledger_summary`。
   - `CognitiveLoop.evolve()` 自动持久化 L2 规则修改提议至 `state/rule_changes.json`（含重复提议去重）。
   - `scripts/batch_backtest.py` 保留错误记录并在批次结束后自动触发 `CognitiveLoop().reflect()`。
4. **测试覆盖**：`tests/test_state_consistency.py` 新增 3 项闭环一致性测试（共 9 项），全部通过。

---

## 🚀 研究进展（2026-08-16 平台恢复后）

**感知输出**（`python worldquant_brain/cli.py perceive`）：
- total_tested=**196**（含 2026-08-16 晚间新增 8 条 `ai_news_scores` 变体）、best_sharpe=**2.53**、submittable=**22**

**平台状态**：✅ **完全恢复**（认证 OK、模拟引擎 OK，6 月卡 35% 故障消失）

**关键诊断**：本地 22 条 submittable 平台检查**全部失败**——普遍 `CLUSTER_TEST`（新检查项）+ `SELF_CORRELATION`，shortinterest3 方向确认已死。

**新方向：ai_news_scores**（MATRIX 新闻情绪，105 字段，coverage=1.0，用户 0-4 竞争极低）：
- **最佳**：`w60_min_neu`（`QPGpgQ7G`）= `0.6*zscore(ts_max(negative_score_minimum_value, 504)) + 0.4*zscore(ts_max(neutral_score_maximum_value, 504))` → **Sharpe 1.10**, fitness 0.72；次佳 `combo_d3`（`LLGvJK16`）Sharpe **1.09**, fitness 0.74；三字段 `tri_w604`（`6XpWvQEP`）Sharpe **1.07**
- EUR 变体已测 2 条（`combo_EUR` -0.03、`nmin_EUR` 0.27），EUR 区域信号显著弱于 USA
- 9 批 68+ 表达式探索完成；信号灯 🟡 YELLOW（算子族 2/6 → 5/6）
- 核心模式：极值字段(min/max) >> median；窗口 22→504 单调递增；negative 做多 + neutral 做多组合有效
- 策略配置已加入 `strategy_config.yaml`（ai_news_scores_longwin, effectiveness 0.85）

**下一步**（未执行）：
- 继续组合微调/引入其他低竞争数据集（如 `ai_factor_transfer`、新 VECTOR 数据集）冲击 1.58
- 达到 1.2+ 后跑提交检查（competition 极低 → prod_corr 有优势）

---

## ⚙️ 框架状态（2026-08-16 修复后）

> 框架层修复已完成，感知链路恢复真实数据。研究进度见下方历史记录。

**感知输出验证**（`python worldquant_brain/cli.py perceive`）：
- total_tested=**130**、best_sharpe=**2.53**、avg_sharpe=0.949、submittable=**22**

**本次框架修复内容**（详见 git log: f186cf2 → bd51084）：
1. **感知链路修复**：status 语义统一（'done'，兼容历史 'ok'）；result_store 统一走 JSON 后端（state/*.json），废弃 SQLite brain.db；130 条历史数据已修复
2. **僵尸状态清理**：292 条遗留任务清理（99 running + 193 failed），保留 78 done；WorkerPool 启动自动崩溃恢复（running→queued）
3. **运行时路径外置**：skill 技能目录、memory、migrate 结果目录均从 /tmp 迁入项目内
4. **安全**：移除所有硬编码凭据（seed_alpha_generator / explore_new_datasets / earnings27_explore），统一从 config/user_config.json 或环境变量读取
5. **测试**：新增 tests/test_state_consistency.py（6 项一致性测试），旧测试加隔离不再污染真实数据
6. **git**：forum.sqlite3 移出 LFS 跟踪（数据文件可再生成），git status/commit 恢复正常

**下一步建议**（研究层面，未执行）：
- 验证平台状态（6 月模拟引擎/提交 API 故障为服务端问题，2 个月后可能已恢复）：`rank(close)` 冒烟测试
- 4 个 SUS-FAIL Alpha（A1nqO7mQ 等）改 INDUSTRY 中性化重测
- 数据集枯竭是根本瓶颈：重新扫描 /data-fields 找新 VECTOR 数据集

---

## 研究进度（2026-06-15 停摆时的状态）

- 当前阶段：**平台严重故障** - 模拟引擎卡10-35%，提交API失效
- 账户状态：**仅1个ACTIVE alpha** (GrnE3oko)
- 模拟引擎：**严重故障** - 卡在10-35%需10+分钟，超时
- 提交API：**失效** - 返回成功但alphas实际UNSUBMITTED
- **测试日期**: 2026-06-15 09:20

## 2026-06-15 09:20 平台状态确认

### 平台Alpha状态（实际查询结果）
| Alpha ID | Platform Status | 本地DB状态 | 说明 |
|----------|----------------|-----------|------|
| GrnE3oko | **ACTIVE** (OS) | SUBMITTED | 唯一真正提交的alpha |
| O0oJvZn1 | UNSUBMITTED | SUBMITTED | 本地DB不一致 |
| XgkA6oeX | UNSUBMITTED | SUBMITTED | 本地DB不一致 |
| xAeGmO8m | UNSUBMITTED | SUBMITTED | 本地DB不一致 |
| e7neMpoN | UNSUBMITTED | None | signed_power但未提交 |
| zq5l8b2V | UNSUBMITTED | None | signed_power power=5失败 |

### 提交API故障根因
- POST /alphas/{id}/submit 返回303重定向到 `http://api.worldquantbrain.com:443/...`（HTTP scheme + HTTPS port）
- RetryableBrainClient有303重定向修复逻辑，但不稳定
- GrnE3oko曾在2026-06-14 19:30成功提交（早于303 bug出现）
- 当前所有提交尝试返回HTTP 400或429（无稳定成功）

### signed_power验证结果
| Alpha | Power | Sharpe | Prod_Corr | CW | 状态 |
|-------|-------|-------|-----------|-----|------|
| e7neMpoN | 10 | 1.61 | 0.682 ✅ | 0.99 | 平台UNSUBMITTED (API 400) |
| zq5l8b2V | 5 | 1.75 | 0.7829 ❌ | 0.738 | FAIL检查 (Prod_Corr + CW) |

**结论**: power=10可通过Prod_Corr但Sharpe仅1.61；power=5 Sharpe更高但Prod_Corr仍超标

### 模拟引擎故障确认
- rank(close)测试：卡35%约9分钟后超时重试，第二次尝试4分钟后完成
- 新dispatch的模拟：卡10-15%，预计需要10+分钟
- 引擎间歇性恢复，但等待时间不可接受

## 2026-06-15 08:45 最新发现

### 模拟引擎状态 (确认恢复)
- 模拟创建成功，需3-4分钟完成
- progress: 10% → 15% → 35% → 80% → COMPLETE
- 单次模拟约180-225秒

### Alpha 6XEWwWWP 测试结果
| 指标 | 值 | 状态 |
|------|-----|------|
| Sharpe | 2.23 | PASS |
| Fitness | 3.63 | PASS |
| PPC | 0.000 | N/A |
| Prod Corr | 0.000 (检测中) | **FAIL实际0.9594** |
| 中性化 | INDUSTRY | 有效 |

### 提交失败原因
- **PROD_CORRELATION: FAIL** - value=0.9594, limit=0.7
- **POWER_POOL_CORRELATION: WARNING** - value=0.9205, limit=0.5
- 表达式与现有production alphas相似度太高

### 新数据集状态
| 数据集 | Badge | 状态 |
|--------|-------|------|
| shortinterest3 | 🟢 | 已饱和，Prod Corr高 |
| risk60 | 🟢 | 已饱和，Prod Corr高 |
| analyst44 | ⚫ | 无数据 |
| earnings27 | ⚫ | 无数据 |

## 核心问题

1. **Production Correlation是主要阻塞**
   - 阈值: 0.7
   - 现有alpha_prod_corr: 0.9594 (超标)
   - 即使INDUSTRY中性化也无法降低
   
2. **数据集饱和**
   - shortinterest3和risk60的VECTOR字段已被大量使用
   - 新数据集无数据

3. **解决方案探索中**
   - signed_power降相关性（已验证e7neMpoN达0.682）
   - 需找到全新表达式模式

## 当前状态摘要

| 指标 | 值 |
|------|-----|
| 总Alpha数 | 131 |
| 已提交(SUBMITTED) | 25 |
| 可提交未提交 | 8 |
| 最佳Sharpe | 2.53 |
| 新增提交 | XgK3kP31(2.36), GrnE3Ez5(1.67) |

## 模拟引擎状态 (2026-06-15 08:10)

- **卡在35%** - 派发的8个signed_power表达式全部卡住
- **服务器端问题** - 无客户端解决方案
- **间歇性恢复** - 早先短暂恢复后再次故障
- **等待中** - 只能等待服务器端恢复

## 2026-06-15 新提交

| Alpha ID | Sharpe | 表达式 | 状态 |
|----------|--------|--------|------|
| XgK3kP31 | 2.36 | zscore(-ts_max(vec_max(mean_loan_rate), 22)) | SUBMITTED |
| GrnE3Ez5 | 1.67 | zscore(-ts_max(vec_max(max_loan_rate), 66)) | SUBMITTED |

## 待解决Alpha问题

| Alpha ID | Sharpe | 失败原因 | 解决方案 |
|----------|--------|----------|----------|
| qMgEkAbj | 2.53 | CW-FAIL(dual-window+win5) | 避免window 5组合 |
| VkOdOMLb | 2.49 | CW-FAIL(dual-window+win5) | 避免window 5组合 |
| Grk2o7wP | 2.34 | CW-FAIL(dual-window+win5) | 避免window 5组合 |
| A1nqO7mQ | 2.46 | SUS-FAIL(1.05<1.07) | 需INDUSTRY中性化 |
| RRNLNY6z | 2.36 | SUS-FAIL(1.0<1.02) | 需INDUSTRY中性化 |
| 1Yo6nJXz | 1.91 | SUS-FAIL | 需INDUSTRY中性化 |
| 78dWLxe8 | 1.84 | SUS-FAIL | 需INDUSTRY中性化 |
| rKWYd0m8 | 2.01 | SUS-FAIL | 需INDUSTRY中性化 |

## 关键发现

1. **INDUSTRY中性化**可修复LOW_SUB_UNIVERSE_SHARPE失败
2. **避免window 5在双窗口组合** - 所有含window 5的双窗口都失败CW
3. **模拟引擎持续卡35%** - 服务器端问题，只能等待

## API状态确认 (2026-06-15 07:30)

### 模拟引擎 (恢复)
- rank(close) 正常完成，Sharpe=0.67
- VECTOR表达式正常工作
- mean_loan_rate w22 → Sharpe=2.34

### 提交API (工作)
- 成功提交: GrnE3Ez5(1.67), O0oGpkkg(2.07), 0mAL5Mkk(2.10), 3qzpa3mX(2.20), MPk0mNM8(2.18), GrnE3oko(2.34), omVWk5am(2.24)
- 429限流: 需要等待30-90秒间隔

## 新提交Alpha (2026-06-15)

| Alpha ID | Sharpe | 表达式 | 状态 |
|----------|--------|--------|------|
| GrnE3oko | 2.34 | zscore(-ts_max(vec_max(mean_loan_rate), 22)) | SUBMITTED |
| omVWk5am | 2.24 | zscore(-ts_max(vec_max(mean_loan_rate), 22) + -ts_max(vec_max(shrt3_bar), 22)) | SUBMITTED |
| 3qzpa3mX | 2.20 | zscore(-ts_max(vec_max(mean_loan_rate), 66)) | SUBMITTED |
| MPk0mNM8 | 2.18 | zscore(-ts_max(vec_max(min_loan_rate), 120)) | SUBMITTED |
| O0oGpkkg | 2.07 | zscore(-ts_max(vec_max(mean_loan_rate), 66)) | SUBMITTED |
| 0mAL5Mkk | 2.10 | zscore(-ts_max(vec_max(loan_rate_volatility), 22)) | SUBMITTED |
| GrnE3Ez5 | 1.67 | zscore(-ts_max(vec_max(max_loan_rate), 66)) | SUBMITTED |

## 新测试的字段 (2026-06-15)

### shortinterest3新字段
| 字段 | AlphaCount | Sharpe | 状态 |
|------|------------|--------|------|
| borrow_activity_score | 9 | 0.98 | 低于目标 |
| loan_utilization_ratio | 17 | 0.85 | 低于目标 |
| available_share_count | 19 | -0.27 | 无效 |
| loaned_share_count | 6 | 测试中 | - |
| average_loan_duration_days | 1 | 测试中 | - |

### 结论
- 新字段(borrow_activity_score, loan_utilization_ratio) Sharpe < 1.0，无替代价值
- 现有最佳模式: mean_loan_rate单窗口22/66, min_loan_rate单窗口120
- mean_loan_rate + shrt3_bar组合(omVWk5am)成功提交

## API状态确认 (2026-06-15 03:18)

### 模拟引擎 (故障)
- 所有模拟卡在 **10%** 进度（包括rank(close)和signed_power表达式）
- 服务器端问题，无客户端解决方案
- 无法创建新Alpha

### 提交API (恢复)
- e7neMpoN (signed_power, Sharpe 1.61) **提交成功**
- xAeGmO8m 失败 PROD_CORRELATION (0.9343 > 0.7)
- 主要问题：**PROD_CORRELATION** - 需要signed_power降相关

### 解决方案
- signed_power(zscore(...), 10) 可将 Prod_Corr 从 >0.9 降到 0.682
- 示例: `signed_power(zscore(-ts_max(vec_max(min_loan_rate), 22)), 10)`

## 新数据集验证 (2026-06-15 02:30)

### 所有新数据集均无数据
| 数据集 | Badge | 状态 |
|--------|-------|------|
| analyst44 | ⚫ 无数据 | 无数据 |
| earnings27 | ⚫ 无数据 | 无数据 |
| pv48 | ⚫ 无数据 | 无数据 |
| analyst_consensus | ⚫ 无数据 | 无数据 |
| news18 | ⚫ 无数据 | 无数据 |

### 现有alphas确认
- pv48: 18个alphas, 最高Sharpe=0.71 (ts_mean模式，非vec_max)
- ern27: 9个alphas, 最高Sharpe=0.24 (使用vec_max但信号弱)
- analyst44: 1个alpha, Sharpe=0.50 (ts_min方向错误)

### 结论
新数据集均无有效信号，无法替代shortinterest3/risk60的地位。

## shortinterest3字段分析 (2026-06-15)

### 31个VECTOR字段
| 字段 | alphaCount | 状态 |
|------|------------|------|
| mean_loan_rate | 31 | 已充分测试，Sharpe 2.53 |
| min_loan_rate | 10 | 已充分测试，Sharpe 2.53 |
| max_loan_rate | 12 | 已测试 |
| shrt3_bar | 1863 | EVENT类型，已测试 |
| loan_utilization_ratio | 17 | **未充分测试** |
| borrow_activity_score | 9 | **未充分测试** |
| loan_rate_volatility | 9 | 已测试 |
| available_share_count | 19 | 未充分测试 |
| loaned_share_count | 6 | 未充分测试 |

### 新字段候选 (低alphaCount)
- loan_utilization_ratio (17)
- borrow_activity_score (9)  
- loaned_share_count (6)
- average_loan_duration_days (1)

## 关键发现

### 模拟引擎故障确认
1. **rank(close) 也卡35%** - 证明是服务器问题，不是表达式问题
2. **所有VECTOR字段都卡** - 无一例外
3. **dispatch任务已下发但无法完成** - 8个任务pending

### CW模式 (已验证)
- **CW-PASS**: 单窗口22/66，mean_loan_rate
- **CW-FAIL**: 双窗口含window 5，min_loan_rate单窗口22

### SUS模式 (已验证)
- **SUS-PASS**: mean_loan_rate单窗口，min_loan_rate单窗口66/120/5
- **SUS-FAIL**: min_loan_rate单窗口22

## 2026-06-14 23:45 状态 (历史)

## 真实Alpha状态

| 指标 | 值 |
|------|-----|
| 总Alpha数 | 113 |
| 已提交(SUBMITTED) | 3 |
| 最佳Sharpe | 2.53 |
| Submittable未提交 | 18 |

### 新提交Alpha (2026-06-14 23:40)
1. xAeGmO8m: Sharpe=2.48 - zscore(-ts_max(vec_max(min_loan_rate), 66))
2. e7L6w5NO: Sharpe=2.47 - zscore(-ts_max(vec_max(min_loan_rate), 5))
3. QPEYPVJX: Sharpe=2.42 - zscore(-ts_max(vec_max(mean_loan_rate), 22)) + zscore(...)

### 待提交Alpha (18个)
- risk60系列: zq5zRWWV(2.26), blvPL7Yp(1.98), kqQmORNd(1.97), 9qJ6d5Yr(1.94), omVzkzAE(1.91)
- shortinterest3系列: RRrQxZWo(2.28), rKWYd0m8(2.01), 1Yo6nJXz(1.91), 78dWLxe8(1.84)
- CW失败: qMgEkAbj(2.53), VkOdOMLb(2.49), Grk2o7wP(2.34)

## API状态 (2026-06-14 23:50)

### 模拟引擎 (间歇性恢复)
- `POST /simulations` 返回 201 (创建成功)
- 模拟完成率：**间歇性** - 有时卡35%，有时正常完成
- Rate limit：429频繁，需等待30-60秒间隔

### 提交API (间歇性工作)
- Submit成功: xAeGmO8m, e7L6w5NO, QPEYPVJX (201)
- Rate limit频繁: 429 Too Many Requests
- 403失败: A1nqO7mQ(SUS), RRNLNY6z(Prod Corr), qMgEkAbj(CW)

### 关键发现
- **模拟引擎曾短暂恢复** - 创建了3个sim并完成
- **rate limit是主要阻塞** - submit和simulation都受限
- **等待是最好的策略** - 30-60秒间隔可部分缓解

## 2026-06-14 21:30 数据集扫描结果

## 2026-06-14 21:30 数据集扫描结果

### GREEN数据集 (2个)
| 数据集 | Badge | Best Sharpe | 状态 |
|--------|-------|-------------|------|
| shortinterest3 | 🟢 | 1.81 | ⚠️ 自相关性Anti-Pattern |
| risk60 | 🟢 | 2.36 | ⚠️ Prod_Corr >0.9 |

### 无数据数据集 (多个)
- analyst44, pv48, analyst_consensus, sentiment23, news18, top30, macro3, flow98, sentiment20 等全部⚫无数据

### Anti-Pattern确认
1. **shortinterest3** - 自相关性太高(Self Corr)，不提交
2. **risk60** - 生产相关性>0.9，所有VECTOR组合都无法通过
3. **平台** - 模拟引擎卡10%/35%，服务器端问题，无客户端解决方案

## 2026-06-14 23:30 严重问题

### 平台状态异常
- **模拟引擎卡10%**: 所有新模拟创建后卡在10%进度，无法完成
- **429并发限制**: `CONCURRENT_SIMULATION_LIMIT_EXCEEDED`，无法创建新模拟
- **提交不生效**: POST /alphas/{id}/submit 返回201，但alpha状态仍为UNSUBMITTED
- **实际已提交Alpha**: 0个 - CURRENT_STATE.md中声称的"23个已提交"全部为UNSUBMITTED

### 已检查的Alpha状态（全部UNSUBMITTED）
| Alpha ID | Sharpe | 状态 |
|----------|--------|------|
| XgkA6oeX | 2.49 | UNSUBMITTED |
| QPEYPVJX | 2.42 | UNSUBMITTED |
| GrkeA5eZ | 2.44 | UNSUBMITTED |
| xAeGmO8m | 2.48 | UNSUBMITTED |
| e7L6w5NO | 2.47 | UNSUBMITTED |
| blvPL7Yp | 1.98 | UNSUBMITTED |

### 服务器端问题（无客户端解决方案）
1. 模拟引擎故障 - 卡10%不完成
2. 提交API返回201但不生效
3. 并发限制 - 无法创建新模拟

## 2026-06-14 20:51 最新发现

### 8个Submittable但未提交Alpha的失败原因
| Alpha ID | Sharpe | 表达式 | 失败原因 |
|----------|--------|--------|----------|
| 1Yo6nJXz | 1.91 | max_loan_rate w22 | LOW_SUB_UNIVERSE_SHARPE |
| GrnE3Ez5 | 1.67 | max_loan_rate w66 | HTTP 429限流 |
| A1nqO7mQ | 2.46 | min_loan_rate w22 | LOW_SUB_UNIVERSE_SHARPE |
| qMgEkAbj | 2.53 | min w5 + min w66 | CONCENTRATED_WEIGHT |
| VkOdOMLb | 2.49 | min w22 + min w5 | CONCENTRATED_WEIGHT |
| Grk2o7wP | 2.34 | min w66 + min w5 | CONCENTRATED_WEIGHT |
| 78dWLxe8 | 1.84 | loan_rate_volatility w120 | LOW_SUB_UNIVERSE_SHARPE |
| rKWYd0m8 | 2.01 | loan_rate_volatility w22+ts_mean | LOW_SUB_UNIVERSE_SHARPE |

### 关键发现：CW与SUS检查模式
- **CW FAIL**：所有双窗口组合含window 5都失败（5+66, 22+5, 66+5）
- **SUS FAIL**：min/max/loan_rate_volatility单窗口22失败；loan_rate_volatility任何窗口都失败
- **单窗口5可提交**：e7L6w5NO (Sharpe 2.47) = zscore(ts_max(min,5)) 已提交
- **mean_loan_rate更安全**：mean单窗口22/66通过SUS，min单窗口22失败SUS

### 修复方案
1. **qMgEkAbj/VkOdOMLb/Grk2o7wP**: 避免双窗口含window5，改用单窗口5或66
2. **A1nqO7mQ**: min单窗口22失败SUS，换用mean单窗口22
3. **ts_mean平滑**: 可降低CW但需验证对Sharpe的影响

## 2026-06-14 20:35 最新状态

### 模拟引擎状态（间歇性）
- 部分表达式成功完成：`zscore(-ts_max(vec_max(mean_loan_rate), 66))` → Sharpe 2.36
- 部分表达式卡住：`zscore(rsk60_offer)`, `zscore(shrt3_bar)` → 卡10%
- 根因：服务器端负载均衡问题，某些请求被路由到故障节点

### 已提交Alpha（23个）
| Alpha ID | Sharpe | 数据集 | 表达式 |
|----------|--------|--------|--------|
| XgkA6oeX | 2.49 | shortinterest3 | ts_mean(zscore(ts_max(min,22)),22) |
| QPEYPVJX | 2.42 | shortinterest3 | zscore(ts_max(mean,22)) + zscore(ts_max(min,22)) |
| GrkeA5eZ | 2.44 | shortinterest3 | zscore(ts_max(mean,22)) |
| xAeGmO8m | 2.48 | shortinterest3 | zscore(ts_max(min,66)) |
| e7L6w5NO | 2.47 | shortinterest3 | zscore(ts_max(min,5)) |
| blvPL7Yp | 1.98 | risk60 | zscore(ts_max(rsk60_offer,22)) |
| ... | ... | ... | ... |

### 字段类型发现
- **EVENT类型字段**：rank/zscore/ts_max不支持
  - analyst44字段（anl44_2_*）：EVENT类型
  - shrt3_bar：EVENT类型
  - rsk60_offer/rsk60_bid：EVENT类型（但可用vec_max包裹）
- **TIME SERIES类型字段**：正常工作
  - mean_loan_rate, min_loan_rate, max_loan_rate
  - loan_rate_volatility

### 关键模式
- `zscore(-ts_max(vec_max(field), window))` - 基础模式
- `ts_mean(zscore(-ts_max(vec_max(field), window)), smoothing)` - 平滑模式
- window取值：5, 22, 66, 120
- INDUSTRY中性化 + truncation=0.08

## 2026-06-14 18:45 API测试结果

### 模拟引擎状态（确认故障）
- rank(close) 模拟卡在 **35%** → 超时
- zscore(ts_max(anl44_2_eps_value, 22)) 卡在 **10%** → 超时
- 服务器端问题，无客户端解决方案
- 认证成功，session正常

### analyst44 字段发现
- **50个VECTOR字段**，10个基础指标
- 基础指标: bps, capex, cfps, dps, ebit, ebitda, ebitdaps, eps, epsr, fcfps
- 字段ID格式: `anl44_2_<metric>_<suffix>`
- 示例: `anl44_2_eps_value`, `anl44_2_ebitda_value`
- **重要**: analyst44是单值时间序列（非多entry），可能不需要vec_max

### 准备测试的表达式（引擎恢复后）
```
# EPS盈利动量
zscore(-ts_max(anl44_2_eps_value, 22))
zscore(-ts_max(anl44_2_eps_value, 66))

# EBITDA动量
zscore(-ts_max(anl44_2_ebitda_value, 22))
zscore(-ts_max(anl44_2_ebitda_value, 66))

# 现金流动量
zscore(-ts_max(anl44_2_cfps_value, 22))
zscore(-ts_max(anl44_2_fcfps_value, 22))

# Book Per Share
zscore(-ts_max(anl44_2_bps_value, 22))
zscore(-ts_max(anl44_2_bps_value, 66))
```

## API状态（严重故障）

### 模拟引擎（故障持续）
- 新模拟创建成功，返回simulation ID
- 轮询时永远卡在10%-35%进度，无法完成
- 服务器端问题，无法完成回测
- **无客户端解决方案**

### 提交API（故障）
- POST返回201但alpha仍显示UNSUBMITTED
- qMgEkAbj实际提交返回403（CONCENTRATED_WEIGHT FAIL）
- 根因：服务器配置问题或延迟处理

### SSL错误
- 连续API调用后出现SSL EOF错误
- 服务器可能在主动断开连接（限流）

## 2026-06-14 下午测试结果

### 模拟引擎状态
- 模拟创建成功，卡在 **10%** 进度（之前是35%）
- 服务器端问题，无法完成回测
- **已尝试**: rank(close) 测试，同样卡10%

### 提交API状态
- HTTP 429 限流严重
- qMgEkAbj (2.53): CONCENTRATED_WEIGHT FAIL
- VkOdOMLb (2.49): CONCENTRATED_WEIGHT FAIL
- A1nqO7mQ (2.46): LOW_SUB_UNIVERSE_SHARPE FAIL
- O0oJvZn1 (2.50): HTTP 429 限流

### 已有12个Alpha已提交（SUBMITTED状态）
- xAeGmO8m (2.48) - 单窗口66 min_loan_rate
- e7L6w5NO (2.47) - 单窗口5 min_loan_rate
- QPEYPVJX (2.42) - 双窗口22+22 mean+min
- XgkA6oeX (2.49) - ts_mean smoothing
- blvPL7Yp (1.98) - rsk60_offer
- omVzkzAE (1.91) - rsk60_offer 窗口66

### 新表达式批次（待引擎恢复）
- ts_mean(zscore(ts_max(mean_loan_rate, 22)), 22)
- ts_mean(zscore(ts_max(rsk60_offer, 22)), 22)
- zscore(ts_max(mean_loan_rate, 66))
- 等8个表达式已dispatch，等待完成

## API状态（严重故障）

### 模拟引擎（故障持续）
- 新模拟创建成功，返回simulation ID
- 轮询时永远卡在10%-35%进度，无法完成
- 服务器端问题，无法完成回测
- **无客户端解决方案**

### 提交API（故障）
- POST返回201但alpha仍显示UNSUBMITTED
- qMgEkAbj实际提交返回403（CONCENTRATED_WEIGHT FAIL）
- 根因：服务器配置问题或延迟处理

### SSL错误
- 连续API调用后出现SSL EOF错误
- 服务器可能在主动断开连接（限流）

## 数据集探索结果

| 数据集 | 字段数 | 类型 | 状态 |
|--------|--------|------|------|
| analyst44 | 797 | VECTOR | 丰富-fundamental指标 |
| pv48 | 26+ | VECTOR | 大部分是行业代码 |
| mdl136 | 0 | - | ❌ 无字段 |
| analyst47 | 6 | MATRIX | ❌ 不适合vec_max |

## 候选Alpha

| Alpha ID | Sharpe | Fitness | 问题 |
|----------|--------|---------|------|
| qMgEkAbj | 2.53 | 5.51 | CONCENTRATED_WEIGHT FAIL |
| O0oJvZn1 | 2.50 | 5.37 | 未提交 |
| VkOdOMLb | 2.49 | 5.58 | 未提交 |
| XgkA6oeX | 2.49 | 5.52 | 未提交 |
| xAeGmO8m | 2.48 | 5.15 | 未提交 |

## 下一步任务

1. **等待模拟引擎恢复** - 服务器端问题
2. **测试analyst44数据集** - 797个VECTOR字段（ebitda/eps/capex等fundamental指标）
3. **降CONCENTRATED_WEIGHT** - 单窗口66最安全，避免window 5

## 2026-06-14 提交结果

### 成功提交（14个）

| Alpha ID | Sharpe | 表达式 | 关键模式 |
|----------|--------|--------|----------|
| XgkA6oeX | 2.49 | ts_mean(zscore(ts_max(min,22)),22) | ts_mean+zscore |
| QPEYPVJX | 2.42 | zscore(ts_max(mean,22)) + zscore(ts_max(min,22)) | 双窗口22+22 |
| GrkeA5eZ | 2.44 | zscore(ts_max(mean,22)) | mean单窗口 |
| GrnE3oko | 2.34 | zscore(ts_max(mean,22)) | mean单窗口 |
| e7L6w5NO | 2.47 | zscore(ts_max(min,5)) | min单窗口5 |
| xAeGmO8m | 2.48 | zscore(ts_max(min,66)) | min单窗口66 |
| N1Aeja6q | 2.29 | 双窗口min+mean 22+22 | 双窗口22+22 |
| RRrQxZWo | 2.28 | 双窗口min+mean22+vol22 | 跨数据集 |
| omVWk5am | 2.24 | mean_loan_rate+shrt3_bar | 跨数据集 |
| 3qzpa3mX | 2.20 | mean_loan_rate w66 | mean单窗口66 |
| MPk0mNM8 | 2.18 | min_loan_rate w120 | min单窗口120 |
| O0oGpkkg | 2.07 | mean_loan_rate w66 | mean单窗口66 |
| 0mAL5Mkk | 2.10 | loan_rate_volatility w22 | volatility单窗口 |
| blNzWNQR | 2.36 | mean_loan_rate w66 | mean单窗口66 |

### 失败（3个）

| Alpha ID | Sharpe | 原因 |
|----------|--------|------|
| qMgEkAbj | 2.53 | CW FAIL - 双窗口5+66 |
| A1nqO7mQ | 2.46 | SUS FAIL - min_loan_rate单窗口22 |
| Grk2o7wP | 2.34 | CW FAIL - 双窗口min 22+5 |

## 关键发现

### CW检查模式
- **CW-FAIL** = 双窗口组合包含window 5 (如5+66, 22+5)
- **CW-PASS** = 单窗口，或双窗口22+22

### SUS检查模式
- **SUS-FAIL** = min_loan_rate单窗口22（但66/120/5可以）
- **SUS-PASS** = mean_loan_rate单窗口（任何窗口）

### 字段差异
- **mean_loan_rate** 单窗口全部通过SUS
- **min_loan_rate** 单窗口22失败SUS（但66/120/5可以）

### 最佳模式
- `ts_mean(zscore(ts_max(min,22)),22)` → Sharpe 2.49
- `zscore(ts_max(mean,22)) + zscore(ts_max(min,22))` → Sharpe 2.42

## 下一步任务

1. **等待OS回测结果** - 验证新提交Alpha的OS表现
2. **探索新数据集** - analyst44, pv48等
3. **继续挖掘shortinterest3** - 发现更多有效模式

## 已提交Alpha（29个）

| Alpha ID | 提交日期 | Sharpe | 数据集 |
|----------|----------|--------|--------|
| GrkYbRY3 | 2026-05-25 | 1.91 | - |
| omnKPLX5 | 2026-05-15 | 1.84 | - |
| NeZvvYq | 2025-04-12 | 2.21 | - |
| ... | ... | 1.58-2.21 | - |

## 核心问题

### 1. Prod Correlation过高
- 所有本地Alpha的Prod Correlation都>0.8
- 阈值是0.7，超过则被拒绝
- 解决方案：signed_power(zscore(...), 10)可以将Prod Corr降到0.682

### 2. 模拟引擎卡35%
- 服务器端问题，所有新模拟无法完成
- 只能等待服务器恢复

## 数据集状态

### analyst44
- 50个VECTOR字段，字段前缀：`anl44_2_*`
- 字段：bps, ebitda, eps, cfps, sales, ni, capex, fcfps等
- 未测试

### pv48
- VECTOR字段：current_industry_code_r3000e, growth_share_change_amt_dynamic等
- MATRIX字段：pv48_constituent_cap, pv48_constituent_sharesout等
- 未测试

## 下一步任务

1. **等待模拟引擎恢复**
2. **使用signed_power变换创建新Alpha**
3. **测试analyst44数据集** - 等引擎恢复后

## 已验证的解决方案

### signed_power降相关性
- `signed_power(zscore(-ts_max(vec_max(min_loan_rate), 22)), 10)` → Prod_Corr=0.682
- 功率参数10可将Prod Correlation从>0.9降到0.682
- 这是通过提交检查的关键

## API状态详情

### 模拟引擎（故障）
- 创建模拟成功，返回simulation ID
- 轮询时永远卡在35%进度，无法完成

### 提交API（严重故障）
- **根因**: 服务器发送303重定向到 `http://api.worldquantbrain.com:443/...`（HTTP scheme + HTTPS port = 无效URL）
- **现象**: 客户端修复URL后再次POST，服务器仍返回303，形成无限重定向循环
- **错误码**: 400 "The plain HTTP request was sent to HTTPS port"
- **影响**: 所有Alpha无法通过API提交，只能通过Web控制台手动提交

## API状态详情

### 模拟引擎（故障）
- 创建模拟成功，返回simulation ID
- 轮询时永远卡住不返回alpha_id
- 尝试等待15分钟仍无结果

### 提交API（故障）
- **O0oJvZn1**: POST返回303 → Location: `http://api.worldquantbrain.com:443/...` (http scheme + HTTPS port 443 = 格式错误)
- **blvPL7Yp**: POST返回429 THROTTLED
- **xAeGmO8m**: 首次POST返回201，后续重试返回429
- 根因：服务器配置问题，WSL2下无客户端解决方案

## 通过PPA的Alpha（9个）

| Alpha ID | Sharpe | Margin | Turnover | 数据集 |
|----------|--------|--------|----------|--------|
| O0oJvZn1 | 2.50 | 0.0354 | 0.0326 | shortinterest3 |
| XgkA6oeX | 2.49 | 0.0403 | 0.0305 | shortinterest3 |
| xAeGmO8m | 2.48 | 0.0419 | 0.0257 | shortinterest3 |
| blNzWNQR | 2.36 | 0.0363 | 0.0246 | shortinterest3 |
| MPk0mNM8 | 2.18 | 0.0449 | 0.0198 | shortinterest3 |
| blvPL7Yp | 1.98 | 0.0285 | 0.0228 | risk60 |
| kqQmORNd | 1.97 | 0.0280 | 0.0230 | risk60 |
| 9qJ6d5Yr | 1.94 | 0.0280 | 0.0230 | risk60 |
| omVzkzAE | 1.91 | 0.0280 | 0.0230 | risk60 |

**注意**: shortinterest3系列有自相关性anti-pattern，risk60系列无此问题

## 关键发现

### API问题 (严重)
1. **模拟引擎卡35%**: 所有模拟在35%进度时卡住，无法完成
2. **提交API返回400错误**: POST请求被拒绝，原因是服务器redirect到http://api.worldquantbrain.com:443/... (HTTP URL带HTTPS端口)，这是服务器配置问题
3. **WSL2网络问题**: POST请求被拦截并被当作HTTP请求处理

### CONCENTRATED_WEIGHT是主要阻塞原因
- **window 5 导致CONCENTRATED_WEIGHT FAIL**：任何包含window 5的表达式都会失败
- **单窗口66最安全**: `zscore(-ts_max(vec_max(field), 66))`

### 验证有效的Alpha (本地测试)
| Alpha ID | Sharpe | 表达式 |
|----------|--------|--------|
| qMgEkAbj | 2.53 | zscore(-ts_max(vec_max(min_loan_rate), 5)) + zscore(-ts_max(vec_max(min_loan_rate), 66)) |
| xAeGmO8m | 2.48 | zscore(-ts_max(vec_max(min_loan_rate), 66)) |
| A1nqO7mQ | 2.46 | zscore(-ts_max(vec_max(min_loan_rate), 22)) |
| QPEYPVJX | 2.42 | zscore(-ts_max(vec_max(mean_loan_rate), 22)) + zscore(-ts_max(vec_max(min_loan_rate), 22)) |

## 关键发现

### CONCENTRATED_WEIGHT是主要阻塞原因
- **window 5 导致CONCENTRATED_WEIGHT FAIL**：任何包含window 5的表达式都会失败
- **window 22+66 组合成功**：O0oJvZn1通过，但qMgEkAbj/VkOdOMLb失败（都是22+66，奇怪）

### API问题
- 模拟引擎：持续卡在35%，无法完成新模拟
- 429限流：连续提交后触发，需等待2-3分钟

### 成功模式
- **ts_mean smoothing**: `ts_mean(zscore(-ts_max(vec_max(field), window)), smoothing)` 可通过CONCENTRATED_WEIGHT
- **单窗口表达式**: `zscore(-ts_max(vec_max(field), 66))` 容易提交
- **多窗口组合**: `zscore(...22) + zscore(...66)` 分散权重

## 候选方向

1. **ts_mean smoothing variations** - 继续探索不同field和window组合
2. **cross-dataset组合** - mean_loan_rate + shrt3_bar 等
3. **等待模拟引擎恢复** - 当前无法进行新的回测

1. **多窗口组合** - 参考O0oJvZn1模式，创建更多多窗口表达式
2. **signed_power降相关性** - 模拟引擎恢复后可尝试
3. **analyst47** - 评级★的数据集，尚未充分探索

## 最佳Alpha (按类别)

### 纯s3 (s3_sector_decay — 16条)
| Alpha ID | 表达式 | Sharpe | 配置 |
|----------|--------|--------|------|
| N1nk8wLe | min_loan_rate w22 | **2.45** | truncation=0.05 |
| N1nkL69E | min_loan_rate w22 | 2.23 | SECTOR中性化 |
| akNXwAW9 | min_loan_rate w22 | 2.18 | decay=2 |
| A1nqeQWW | mean_loan_rate w22 | 2.07 | SECTOR中性化 |
| N1nW00Pe | max_loan_rate w5 | 1.98 | decay=8 |

### 跨数据集 (s3x — 9条)
| Alpha ID | 表达式 | Sharpe |
|----------|--------|--------|
| MPb9zdMo | min22 + close22 | 2.26 |
| 78xg2pa2 | mean22 + close22 | 2.11 |
| 0mAn6v7r | min22 + vol22 | 1.99 |
| XgkXMXp0 | max5 + close22 | 1.89 |

### 产品相关性测试 (spc — 多条)
| Alpha ID | 表达式 | Sharpe | 备注 |
|----------|--------|--------|------|
| e7neMpoN | signed_power(zscore(min22), 10) | 1.61 | fitness=6.89, ppc=0.016, turnover=0.125, **Concentrated Weight待修复** |
| P0njKg2J | min22 + CROWDING | 2.19 | |
| 1YoVY9WW | min22 + vec_avg(min) | 1.91 | turnover 0.23过高 |

## 提交检查状态

**已有成功提交的 Alpha** ✅

| Alpha ID | Sharpe | Prod Corr | Self Corr | CW | 状态 |
|----------|--------|-----------|-----------|-----|------|
| e7neMpoN | 1.61 | **0.682** ✅ | 0.347 | 0.99 ❌ | ⚠️ 待修复CW |

> 表达式: `signed_power(zscore(-ts_max(vec_max(min_loan_rate), 22)), 10)`
> 通过检查: Sharpe、Fitness、Turnover、Prod Corr、Self Corr、Sub-Universe、2Y Sharpe、Pyramid

## 已确认的结论

### 有效策略
- **truncation=0.05** → 比SECTOR中性化更有效提升Sharpe
- **close/volume 加法组合** → 保留信号 (EPS/lowvol无效)
- **CROWDING中性化** → 可行，min_loan_rate达2.19
- **decay=2~8** → 小幅提升，最佳值因字段而异

### 无效策略
- `rank()`包裹 → Sharpe暴跌 (2.18→0.65)
- `ts_rank()` → Sharpe 0.58 (全灭)
- `signed_power×0.3` → 破坏信号 (2.18→0.89)
- `ts_min+vec_min` → 方向反了 (Sharpe负)
- EPS作为附加信号 → 始终<1.0
- 外层zscore → 零增益

## 数据集状态

### shortinterest3 — ⚠️ 不提交（自相关性太高）
- 26个Alpha Sharpe≥1.58，但**自相关性(Self Corr)过高**
- 决定：不提交shortinterest3衍生Alpha，换方向探索新数据集

### 数据集探索结果
| 数据集 | 测试数 | 最佳Sharpe | 状态 |
|--------|--------|------------|------|
| **shortinterest3** | 26个可提交 | **2.53** | ⚠️ 不提交（自相关性高） |
| **earnings27** | 2个 | 0.24 | ❌ DEAD |
| **ai_equity_alpha** | 8个 | 运行中 | ⏳ |

## 最佳Alpha Top 5
1. **qMgEkAbj** — Sharpe 2.53 (shortinterest3) — 不提交
2. **O0oJvZn1** — Sharpe 2.50 (shortinterest3) — 不提交
3. **VkOdOMLb** — Sharpe 2.49 (shortinterest3) — 不提交
4. **xAeGmO8m** — Sharpe 2.48 (shortinterest3) — 不提交
5. **e7L6w5NO** — Sharpe 2.47 (shortinterest3) — 不提交

## 下一步任务

1. **等待 ai_equity_alpha 结果** — 探索新的VECTOR数据集
2. **探索其他数据集** — analyst4/10/14, mdl136, pv48 等

## API状态

- TOP3000 Universe正常
- VECTOR字段需 vec_min/vec_max 包裹
- 429限流存在，模拟轮询需要轮询等待
