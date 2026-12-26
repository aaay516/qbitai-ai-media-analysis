-- 量子位 AI 媒体资讯分析 · MySQL 8.0 版核心指标
-- 数据库：qbitai（MySQL 8.0；表结构见 sql/schema_mysql.sql）
-- 运行：python src/run_sql_mysql.py
-- 表：articles（文章） / labels（主题、是否 Agent） / article_tech（技术方向，一行一个） / article_company（公司，一行一个）
-- Q1–Q8 与 SQLite 版 sql/analysis.sql 口径一致（仅改写 MySQL 语法：GLOB→REGEXP_LIKE、substr→DATE_FORMAT）
-- Q9–Q12 是 MySQL 版新增：窗口函数 + CTE

-- Q1 周发文量趋势（37 周）
SELECT week,
       COUNT(*) AS article_count
FROM articles
GROUP BY week
ORDER BY week;

-- Q2 主题分布（8 类主题：篇数与占比）
SELECT l.topic,
       COUNT(*) AS article_count,
       ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM labels), 1) AS pct
FROM labels l
GROUP BY l.topic
ORDER BY article_count DESC;

-- Q3 技术方向占比（多选：占比 = 涉及该方向的篇数 / 总篇数 2146；多选合计 > 100%）
SELECT t.tech,
       COUNT(*) AS article_count,
       ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM articles), 1) AS pct
FROM article_tech t
GROUP BY t.tech
ORDER BY article_count DESC;

-- Q4 公司提及 Top10（同一篇同一公司只计 1 次；入库时已做别名归一）
SELECT c.company,
       COUNT(*) AS article_count,
       ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM articles), 1) AS pct
FROM article_company c
GROUP BY c.company
ORDER BY article_count DESC
LIMIT 10;

-- Q5 标题特征：平均长度 / 问句标题占比 / 含数字标题占比
SELECT COUNT(*) AS total,
       ROUND(AVG(title_len), 1) AS avg_title_len,
       SUM(CASE WHEN title LIKE '%?%' OR title LIKE '%？%' THEN 1 ELSE 0 END) AS question_titles,
       ROUND(SUM(CASE WHEN title LIKE '%?%' OR title LIKE '%？%' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS question_pct,
       SUM(CASE WHEN REGEXP_LIKE(title, '[0-9]') THEN 1 ELSE 0 END) AS number_titles,
       ROUND(SUM(CASE WHEN REGEXP_LIKE(title, '[0-9]') THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS number_pct
FROM articles;

-- Q6a Agent 相关文章占比（口径 A：is_agent_related 字段，LLM 判定是否与 Agent 直接相关）
SELECT ROUND(SUM(is_agent_related) * 100.0 / COUNT(*), 1) AS agent_flag_pct
FROM labels;

-- Q6b Agent 相关文章占比（口径 B：技术方向里含 Agent）
SELECT ROUND(COUNT(DISTINCT url) * 100.0 / (SELECT COUNT(*) FROM articles), 1) AS agent_tech_pct
FROM article_tech
WHERE tech = 'Agent';

-- Q7 月度 Agent 相关文章占比（技术方向含 Agent；LEFT JOIN + 条件 COUNT DISTINCT）
SELECT DATE_FORMAT(a.publish_date, '%Y-%m') AS month,
       COUNT(DISTINCT a.url) AS article_count,
       COUNT(DISTINCT CASE WHEN t.tech = 'Agent' THEN a.url END) AS agent_articles,
       ROUND(COUNT(DISTINCT CASE WHEN t.tech = 'Agent' THEN a.url END) * 100.0 / COUNT(DISTINCT a.url), 1) AS agent_pct
FROM articles a
LEFT JOIN article_tech t ON t.url = a.url
GROUP BY DATE_FORMAT(a.publish_date, '%Y-%m')
ORDER BY month;

-- Q8 各主题中「技术方向含 Agent」的比例（相关子查询 EXISTS）
SELECT l.topic,
       COUNT(*) AS article_count,
       SUM(CASE WHEN EXISTS (SELECT 1 FROM article_tech t WHERE t.url = l.url AND t.tech = 'Agent') THEN 1 ELSE 0 END) AS agent_articles,
       ROUND(SUM(CASE WHEN EXISTS (SELECT 1 FROM article_tech t WHERE t.url = l.url AND t.tech = 'Agent') THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS agent_pct
FROM labels l
GROUP BY l.topic
ORDER BY agent_pct DESC;

-- =============================================================
-- 以下 Q9–Q12 为 MySQL 8.0 新增：窗口函数 + CTE
-- =============================================================

-- Q9 每月各主题文章数及在当月的占比（窗口函数：SUM() OVER 按月份分组求当月总数）
SELECT DATE_FORMAT(a.publish_date, '%Y-%m') AS month,
       l.topic,
       COUNT(*) AS article_count,
       ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (PARTITION BY DATE_FORMAT(a.publish_date, '%Y-%m')), 1) AS pct_in_month
FROM articles a
JOIN labels l ON l.url = a.url
GROUP BY DATE_FORMAT(a.publish_date, '%Y-%m'), l.topic
ORDER BY month, article_count DESC;

-- Q10 月度 Agent 占比及环比变化（CTE + LAG：与上月占比差，单位百分点）
WITH monthly AS (
    SELECT DATE_FORMAT(a.publish_date, '%Y-%m') AS month,
           COUNT(DISTINCT a.url) AS article_count,
           COUNT(DISTINCT CASE WHEN t.tech = 'Agent' THEN a.url END) AS agent_articles,
           ROUND(COUNT(DISTINCT CASE WHEN t.tech = 'Agent' THEN a.url END) * 100.0 / COUNT(DISTINCT a.url), 1) AS agent_pct
    FROM articles a
    LEFT JOIN article_tech t ON t.url = a.url
    GROUP BY DATE_FORMAT(a.publish_date, '%Y-%m')
)
SELECT month,
       article_count,
       agent_articles,
       agent_pct,
       LAG(agent_pct) OVER (ORDER BY month) AS prev_agent_pct,
       ROUND(agent_pct - LAG(agent_pct) OVER (ORDER BY month), 1) AS agent_pct_change
FROM monthly
ORDER BY month;

-- Q11 每个主题下被提及最多的公司 Top3（CTE + ROW_NUMBER 分组排名）
WITH topic_company AS (
    SELECT l.topic,
           c.company,
           COUNT(*) AS article_count
    FROM labels l
    JOIN article_company c ON c.url = l.url
    GROUP BY l.topic, c.company
),
ranked AS (
    SELECT topic,
           company,
           article_count,
           ROW_NUMBER() OVER (PARTITION BY topic ORDER BY article_count DESC, company) AS rn
    FROM topic_company
)
SELECT topic, rn, company, article_count
FROM ranked
WHERE rn <= 3
ORDER BY topic, rn;

-- Q12 周度发文量及累计发文量（窗口函数：SUM() OVER 按周累计）
SELECT week,
       COUNT(*) AS weekly_count,
       SUM(COUNT(*)) OVER (ORDER BY week) AS cumulative_count
FROM articles
GROUP BY week
ORDER BY week;
