import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Button, Col, Row, Spin } from "antd";
import { ArrowRightOutlined } from "@ant-design/icons";
import dayjs from "dayjs";
import client from "../api/client";
import ActivityCard from "../components/ActivityCard.jsx";

export default function Home() {
  const [data, setData] = useState(null);
  const [articles, setArticles] = useState([]);

  useEffect(() => {
    client.get("/overview/").then((r) => setData(r.data)).catch(() => {});
    client
      .get("/articles/?page_size=5")
      .then((r) => setArticles(r.data.results || []))
      .catch(() => {});
  }, []);

  if (!data) {
    return (
      <div style={{ padding: "140px 0", textAlign: "center" }}>
        <Spin size="large" />
      </div>
    );
  }

  const { stats, upcoming, anniversary } = data;

  return (
    <>
      <section className="fy-hero">
        <svg className="fy-mountain" viewBox="0 0 1440 200" preserveAspectRatio="none">
          <path d="M0 200 L160 90 L300 150 L480 40 L650 140 L820 60 L980 150 L1160 70 L1300 140 L1440 80 L1440 200 Z" fill="#ffffff" opacity="0.35" />
          <path d="M0 200 L200 130 L360 180 L560 100 L740 175 L920 110 L1100 180 L1280 120 L1440 170 L1440 200 Z" fill="#ffffff" opacity="0.25" />
        </svg>
        <div className="fy-container fy-hero-inner">
          <div className="fy-hero-grid">
            <div>
              <div className="fy-hero-tag">SINCE {data.established} · 中国农业大学</div>
              <h1>
                向山而行，
                <br />
                与云为伴。
              </h1>
              <p>
                峰云社是校内户外运动社团。周末徒步、假期长线、冬季集训，
                我们在山野里学会判断、协作和照顾彼此。
              </p>
              <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
                <Button
                  type="primary"
                  size="large"
                  style={{ background: "#E8B04B", borderColor: "#E8B04B", color: "#3a2500", fontWeight: 600 }}
                  href="/join"
                >
                  申请加入峰云社
                </Button>
                <Button
                  size="large"
                  ghost
                  style={{ color: "#fff", borderColor: "rgba(255,255,255,.55)" }}
                  href="/activities"
                >
                  查看近期活动
                </Button>
              </div>
            </div>

            {upcoming[0] && (
              <div className="fy-hero-card">
                <div className="fy-hero-card-label">下一场 · {upcoming[0].category_display}</div>
                <div className="fy-hero-card-title">{upcoming[0].title}</div>
                <div className="fy-hero-card-meta">
                  <span>{dayjs(upcoming[0].start_time).format("MM 月 DD 日 HH:mm")}</span>
                  <span>{upcoming[0].location}</span>
                </div>
                <div className="fy-hero-card-foot">
                  <span>
                    已报名 {upcoming[0].approved_count}/{upcoming[0].capacity}
                  </span>
                  <a href={`/activities/${upcoming[0].id}`}>了解详情 →</a>
                </div>
              </div>
            )}
          </div>
        </div>
      </section>

      <div className="fy-container">
        <div className="fy-stat-strip">
          <div className="fy-stat-item">
            <b>{stats.members}</b>
            <span>在册社员</span>
          </div>
          <div className="fy-stat-item">
            <b>{stats.activities}</b>
            <span>累计活动</span>
          </div>
          <div className="fy-stat-item">
            <b>{stats.registrations}</b>
            <span>累计报名</span>
          </div>
          <div className="fy-stat-item">
            <b>{stats.gear_kinds}</b>
            <span>在库装备种类</span>
          </div>
        </div>
      </div>

      <section className="fy-section">
        <div className="fy-container">
          <div className="fy-section-head">
            <div>
              <h2>近期活动</h2>
              <div className="sub">报名开放中，名额有限</div>
            </div>
            <Link to="/activities">
              全部活动 <ArrowRightOutlined />
            </Link>
          </div>
          <Row gutter={[20, 20]}>
            {upcoming.map((a) => (
              <Col xs={24} sm={12} lg={6} key={a.id}>
                <ActivityCard activity={a} />
              </Col>
            ))}
          </Row>
        </div>
      </section>

      <section style={{ paddingBottom: 56 }}>
        <div className="fy-container">
          <div className="fy-anniv">
            <div>
              <div style={{ letterSpacing: 3, fontSize: 13, color: "#cfe6d8" }}>
                峰云社 · 二十三周年
              </div>
              <h2 style={{ color: "#fff", margin: "10px 0 8px", fontSize: 28 }}>
                老社员回家，一起看走过的山
              </h2>
              <p style={{ margin: 0, color: "rgba(255,255,255,.78)", maxWidth: 520 }}>
                {anniversary.date} · 东校区报告厅。兄弟社团祝福、历届影像回顾、老队员分享。
              </p>
              <Button
                style={{ marginTop: 18 }}
                ghost
                href="/anniversary"
              >
                进入社庆专题
              </Button>
            </div>
            <div style={{ textAlign: "center" }}>
              <div className="fy-countdown">
                {anniversary.days_left != null && anniversary.days_left >= 0
                  ? anniversary.days_left
                  : 0}
              </div>
              <div style={{ color: "#cfe6d8", fontSize: 13, letterSpacing: 2 }}>
                天后 · {dayjs(anniversary.date).format("MM 月 DD 日")}
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="fy-section" style={{ paddingTop: 0 }}>
        <div className="fy-container">
          <Row gutter={[28, 28]}>
            <Col xs={24} lg={14}>
              <div className="fy-section-head">
                <div>
                  <h2>新闻公告</h2>
                  <div className="sub">招新、训练、安全须知</div>
                </div>
                <Link to="/news">
                  更多 <ArrowRightOutlined />
                </Link>
              </div>
              <div className="fy-card" style={{ padding: "8px 22px" }}>
                {articles.map((a) => (
                  <div className="fy-article-item" key={a.id}>
                    <span className="date">
                      {dayjs(a.published_at || a.created_at).format("YYYY-MM-DD")}
                    </span>
                    <Link className="title" to={`/news/${a.id}`}>
                      {a.title}
                    </Link>
                  </div>
                ))}
                {articles.length === 0 && (
                  <div style={{ padding: "30px 0", color: "#8a9a90" }}>暂无内容</div>
                )}
              </div>
            </Col>

            <Col xs={24} lg={10}>
              <div className="fy-section-head">
                <div>
                  <h2>关于峰云社</h2>
                </div>
              </div>
              <div className="fy-card" style={{ padding: 24 }}>
                <p style={{ lineHeight: 2, marginTop: 0, color: "#3a4a40" }}>
                  峰云社成立于 2003 年，是学校历史最久的户外类社团之一。
                  我们组织周末短线、假期长线、冬季集训与攀岩体验，
                  也负责装备管理与安全培训。
                </p>
                <div className="fy-quote" style={{ margin: "18px 0" }}>
                  “山不会因为你去或不去而改变，
                  <br />
                  但你会。”
                </div>
                <Link to="/about">
                  了解组织架构与历史 <ArrowRightOutlined />
                </Link>
              </div>
            </Col>
          </Row>
        </div>
      </section>
    </>
  );
}