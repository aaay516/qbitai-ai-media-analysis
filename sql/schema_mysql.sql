-- =============================================================
-- 量子位 AI 媒体资讯分析 · MySQL 8.0 表结构（数据库 qbitai）
-- 运行：python src/export_to_mysql.py（会自动执行本文件）
-- 对照：data/qbitai.db 的 SQLite 版 4 张表，这里升级为
--       MySQL 类型 + 主键/外键/CHECK 约束 + 索引 + 3 个视图
-- =============================================================

CREATE DATABASE IF NOT EXISTS qbitai
  DEFAULT CHARACTER SET utf8mb4;

USE qbitai;

-- 先删视图再删表（可重复执行）
DROP VIEW IF EXISTS v_monthly_agent_rate;
DROP VIEW IF EXISTS v_topic_share;
DROP VIEW IF EXISTS v_weekly_counts;
DROP TABLE IF EXISTS article_company;
DROP TABLE IF EXISTS article_tech;
DROP TABLE IF EXISTS labels;
DROP TABLE IF EXISTS articles;

-- 1. 文章表：一篇文章一行
CREATE TABLE articles (
    url           VARCHAR(255)  NOT NULL COMMENT '文章链接（主键）',
    title         VARCHAR(300)  NOT NULL COMMENT '标题',
    publish_date  DATE          NOT NULL COMMENT '发布日期',
    tags          VARCHAR(255)  NULL     COMMENT '页面标签（| 分隔，可能为空）',
    word_count    INT UNSIGNED  NOT NULL COMMENT '正文字数',
    week          DATE          NOT NULL COMMENT '该周周一日期（周维度）',
    title_len     SMALLINT UNSIGNED NOT NULL COMMENT '标题字数',
    PRIMARY KEY (url),
    KEY idx_articles_week (week),
    KEY idx_articles_publish_date (publish_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='文章表';

-- 2. 标签结果表：一篇文章一个主题 + 是否 Agent 相关（外键关联文章表）
CREATE TABLE labels (
    url               VARCHAR(255) NOT NULL COMMENT '文章链接',
    topic             VARCHAR(20)  NOT NULL COMMENT '主题：模型发布/产品发布/融资/论文解读/行业报告/政策/活动/其他',
    is_agent_related  TINYINT(1)   NOT NULL COMMENT '是否 Agent 相关（0/1）',
    PRIMARY KEY (url),
    KEY idx_labels_topic (topic),
    CONSTRAINT fk_labels_article FOREIGN KEY (url) REFERENCES articles(url) ON DELETE CASCADE,
    CONSTRAINT chk_labels_agent CHECK (is_agent_related IN (0, 1))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='LLM 标注结果表';

-- 3. 文章-技术方向表：多值拆开，一行一个方向（一篇文章可对应多行）
CREATE TABLE article_tech (
    url   VARCHAR(255) NOT NULL COMMENT '文章链接',
    tech  VARCHAR(20)  NOT NULL COMMENT '技术方向：大模型/Agent/多模态/具身智能/芯片算力/AI4Science',
    PRIMARY KEY (url, tech),
    KEY idx_tech (tech),
    CONSTRAINT fk_tech_article FOREIGN KEY (url) REFERENCES articles(url) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='文章-技术方向表';

-- 4. 文章-公司表：多值拆开 + 别名归一，一行一个公司（一篇文章可对应多行）
CREATE TABLE article_company (
    url      VARCHAR(255) NOT NULL COMMENT '文章链接',
    company  VARCHAR(50)  NOT NULL COMMENT '公司名（已按 company_aliases.py 归一）',
    PRIMARY KEY (url, company),
    KEY idx_company (company),
    CONSTRAINT fk_company_article FOREIGN KEY (url) REFERENCES articles(url) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='文章-公司表';

-- -------------------------------------------------------------
-- 3 个视图：把高频统计口径固化，查询时直接 SELECT * FROM 视图
-- -------------------------------------------------------------

-- 周发文量（对应 Q1）
CREATE VIEW v_weekly_counts AS
SELECT week, COUNT(*) AS article_count
FROM articles
GROUP BY week;

-- 主题分布（对应 Q2）
CREATE VIEW v_topic_share AS
SELECT topic,
       COUNT(*) AS article_count,
       ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM labels), 1) AS pct
FROM labels
GROUP BY topic;

-- 月度 Agent 相关文章占比（对应 Q7，口径：技术方向含 Agent）
CREATE VIEW v_monthly_agent_rate AS
SELECT DATE_FORMAT(a.publish_date, '%Y-%m') AS month,
       COUNT(DISTINCT a.url) AS article_count,
       COUNT(DISTINCT CASE WHEN t.tech = 'Agent' THEN a.url END) AS agent_articles,
       ROUND(COUNT(DISTINCT CASE WHEN t.tech = 'Agent' THEN a.url END) * 100.0 / COUNT(DISTINCT a.url), 1) AS agent_pct
FROM articles a
LEFT JOIN article_tech t ON t.url = a.url
GROUP BY DATE_FORMAT(a.publish_date, '%Y-%m');
