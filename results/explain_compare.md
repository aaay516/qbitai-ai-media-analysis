# 索引效果验证（EXPLAIN 对照）

- 环境：MySQL 8.0.46，数据库 `qbitai`
- 方法：同一条查询分别用「正常走索引」和 `IGNORE INDEX (...)` 强制全表路径，对比 `EXPLAIN` 执行计划
- 说明：表只有两千到四千行，属于小表；`rows` 是优化器预估的扫描行数。真实耗时在毫秒级，这里验证的是访问路径变化（`type` 列：`ref` = 按索引等值定位，`ALL`/`index` = 全表/全索引扫描）。数据量越大，索引减少扫描行的效果越明显。

## 按周查询文章

查询：`WHERE week = '2026-07-13'`（当周 90 篇文章）

- **走索引**：type=`ref`，key=`idx_articles_week`，rows=`90`，Extra=`-`
- **IGNORE INDEX（全表）**：type=`ALL`，key=`(无)`，rows=`2042`，Extra=`Using where`

结论：走索引扫描约 90 行，全表约 2042 行，扫描行数降为约 1/23。

## 按技术方向查询文章

查询：`WHERE tech = 'Agent'`（覆盖索引：只查 url，从索引即可取到）

- **走索引**：type=`ref`，key=`idx_tech`，rows=`778`，Extra=`Using index`
- **IGNORE INDEX（全表）**：type=`index`，key=`PRIMARY`，rows=`3691`，Extra=`Using where; Using index`

结论：走索引扫描约 778 行，全表约 3691 行，扫描行数降为约 1/5。

## 按公司查询文章

查询：`WHERE company = 'OpenAI'`（覆盖索引）

- **走索引**：type=`ref`，key=`idx_company`，rows=`297`，Extra=`Using index`
- **IGNORE INDEX（全表）**：type=`index`，key=`PRIMARY`，rows=`4308`，Extra=`Using where; Using index`

结论：走索引扫描约 297 行，全表约 4308 行，扫描行数降为约 1/15。
