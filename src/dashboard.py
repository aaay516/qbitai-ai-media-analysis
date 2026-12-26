# 量子位 AI 媒体资讯分析 · Streamlit 交互看板（数据来自 MySQL 数据库 qbitai）
# 用法：streamlit run src/dashboard.py（浏览器打开 http://localhost:8501）
# 说明：需要先运行 python src/export_to_mysql.py 导入数据，.env 里配好 MYSQL_*
import os
from pathlib import Path

import pandas as pd
import pymysql
import streamlit as st
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

st.set_page_config(page_title="量子位 AI 媒体资讯分析看板", layout="wide")


def query_df(conn, sql):
    with conn.cursor() as cur:
        cur.execute(sql)
        cols = [d[0] for d in cur.description]
        return pd.DataFrame(cur.fetchall(), columns=cols)


@st.cache_data
def load_data():
    conn = pymysql.connect(
        host=os.getenv("MYSQL_HOST", "127.0.0.1"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD"),
        database=os.getenv("MYSQL_DATABASE", "qbitai"),
        charset="utf8mb4",
    )
    articles = query_df(conn, "SELECT url, title, publish_date, week, word_count, title_len FROM articles")
    labels = query_df(conn, "SELECT url, topic, is_agent_related FROM labels")
    tech = query_df(conn, "SELECT url, tech FROM article_tech")
    company = query_df(conn, "SELECT url, company FROM article_company")
    conn.close()
    articles["publish_date"] = pd.to_datetime(articles["publish_date"])
    articles["month"] = articles["publish_date"].dt.strftime("%Y-%m")
    articles["week"] = articles["week"].astype(str)
    return articles, labels, tech, company


articles, labels, tech, company = load_data()

# ---------- 侧栏筛选 ----------
st.sidebar.header("筛选条件")
months = sorted(articles["month"].unique())
month_range = st.sidebar.select_slider("月份范围", options=months, value=(months[0], months[-1]))
sel_topics = st.sidebar.multiselect("主题", options=sorted(labels["topic"].unique()),
                                    default=sorted(labels["topic"].unique()))
sel_techs = st.sidebar.multiselect("技术方向（可多选，不选 = 不限）", options=sorted(tech["tech"].unique()))

# ---------- 按筛选条件过滤 ----------
urls = set(articles.loc[articles["month"].between(month_range[0], month_range[1]), "url"])
urls &= set(labels.loc[labels["topic"].isin(sel_topics), "url"]) if sel_topics else set()
if sel_techs:
    urls &= set(tech.loc[tech["tech"].isin(sel_techs), "url"])

art = articles[articles["url"].isin(urls)]
lab = labels[labels["url"].isin(urls)]
tech_f = tech[tech["url"].isin(urls)]
comp_f = company[company["url"].isin(urls)]

st.title("量子位 AI 媒体资讯分析看板")
st.caption(f"数据来源：量子位（qbitai.com）近 8 个月全量文章 · MySQL 数据库 qbitai · "
           f"当前筛选：{month_range[0]} ~ {month_range[1]}")

if art.empty:
    st.warning("当前筛选条件下没有文章，请调整左侧筛选条件。")
    st.stop()

# ---------- 指标卡 ----------
c1, c2, c3, c4 = st.columns(4)
c1.metric("文章总数", f"{len(art):,}")
c2.metric("周均发文", f"{len(art) / art['week'].nunique():.1f} 篇")
c3.metric("Agent 相关占比", f"{lab['is_agent_related'].mean() * 100:.1f}%")
c4.metric("提及最多公司", comp_f["company"].value_counts().idxmax() if len(comp_f) else "-")

# ---------- 图表 ----------
col1, col2 = st.columns(2)
with col1:
    st.subheader("周发文量趋势")
    weekly = art["week"].value_counts().sort_index().rename_axis("week").reset_index(name="article_count")
    st.bar_chart(weekly, x="week", y="article_count")
with col2:
    st.subheader("主题分布")
    topics = lab["topic"].value_counts().rename_axis("topic").reset_index(name="article_count")
    st.bar_chart(topics, x="topic", y="article_count")

col3, col4 = st.columns(2)
with col3:
    st.subheader("技术方向篇数（多选，合计 > 文章数）")
    techs = tech_f["tech"].value_counts().rename_axis("tech").reset_index(name="article_count")
    st.bar_chart(techs, x="tech", y="article_count")
with col4:
    st.subheader("月度 Agent 相关文章占比（%）")
    monthly = (lab.merge(art[["url", "month"]], on="url")
                  .groupby("month")["is_agent_related"].mean().mul(100).round(1)
                  .reset_index(name="agent_pct"))
    st.line_chart(monthly, x="month", y="agent_pct")

st.subheader("公司提及 Top10（篇数）")
top_comp = comp_f["company"].value_counts().head(10).rename_axis("company").reset_index(name="article_count")
st.bar_chart(top_comp, x="company", y="article_count", horizontal=True)

with st.expander("查看筛选结果中的文章（前 20 条）"):
    st.dataframe(art.merge(lab, on="url")[["publish_date", "title", "topic", "word_count"]]
                 .sort_values("publish_date", ascending=False).head(20),
                 hide_index=True, use_container_width=True)
