import { useEffect, useState } from "react";
import { Card, Col, Row, Tag, Timeline } from "antd";
import PageBanner from "../components/PageBanner.jsx";
import client from "../api/client";

const HISTORY = [
  { year: "2003", text: "峰云社成立，第一批队员从香山开始拉练。" },
  { year: "2008", text: "建立装备库制度，后勤部开始统一管理帐篷与睡袋。" },
  { year: "2014", text: "首次组织寒假冬训，形成“每周三练”的传统。" },
  { year: "2019", text: "开辟京西多条长线，黄草梁、海坨山成为经典线路。" },
  { year: "2023", text: "二十周年社庆，历届社员返校。" },
  { year: "2026", text: "二十三周年，社务系统上线，活动与装备全面数字化。" },
];

export default function About() {
  const [depts, setDepts] = useState([]);

  useEffect(() => {
    client.get("/departments/").then((r) => setDepts(r.data.results || r.data)).catch(() => {});
  }, []);

  return (
    <>
      <PageBanner title="社团简介" desc="二十三年，一群人，一座座山" />

      <section className="fy-section">
        <div className="fy-container">
          <Row gutter={[32, 24]}>
            <Col xs={24} lg={14}>
              <h2 style={{ marginTop: 0 }}>我们是谁</h2>
              <p style={{ lineHeight: 2.1, color: "#3a4a40", fontSize: 15 }}>
                中国农业大学峰云社成立于 2003 年，是校内以户外运动为核心的社团。
                日常活动包括周末近郊徒步、节假日长线穿越、冬季体能集训、攀岩与露营。
              </p>
              <p style={{ lineHeight: 2.1, color: "#3a4a40", fontSize: 15 }}>
                社团实行部门制管理：外联部负责对外联络与资源，后勤部负责装备与物资，
                宣传部负责影像与内容，训练部负责线路踩点、体能计划与安全评估，
                技术部维护社团系统与数据。
              </p>
              <div className="fy-quote">
                我们不追求打卡式的“征服”，
                更在意每一次出发前的评估、路上的照应，和全员平安回校。
              </div>
            </Col>
            <Col xs={24} lg={10}>
              <Card title="社团档案" variant="borderless" style={{ background: "#fff" }}>
                <p style={{ margin: "6px 0" }}>
                  <b>成立时间：</b>2003 年
                </p>
                <p style={{ margin: "6px 0" }}>
                  <b>社团类型：</b>户外运动 / 体育类
                </p>
                <p style={{ margin: "6px 0" }}>
                  <b>指导单位：</b>共青团中国农业大学委员会
                </p>
                <p style={{ margin: "6px 0" }}>
                  <b>活动范围：</b>北京周边山区及国内经典徒步线路
                </p>
                <p style={{ margin: "6px 0" }}>
                  <b>核心制度：</b>活动风险评估、免责声明、装备借还登记
                </p>
              </Card>
            </Col>
          </Row>
        </div>
      </section>

      <section className="fy-section" style={{ paddingTop: 0 }}>
        <div className="fy-container">
          <div className="fy-section-head">
            <div>
              <h2>组织架构</h2>
              <div className="sub">一名社长、两名副社长，下设五个部门</div>
            </div>
          </div>
          <Row gutter={[18, 18]}>
            {depts.map((d) => (
              <Col xs={24} sm={12} lg={8} key={d.id}>
                <Card
                  variant="borderless"
                  style={{ height: "100%", borderTop: "3px solid #00873C" }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between" }}>
                    <h3 style={{ margin: 0 }}>{d.name}</h3>
                    <Tag color="green">{d.member_count} 人</Tag>
                  </div>
                  <p style={{ color: "#6b7d72", marginTop: 10, lineHeight: 1.9 }}>
                    {d.duty || "部门职责待补充"}
                  </p>
                  {d.leader_name && (
                    <p style={{ margin: 0, fontSize: 13, color: "#8a9a90" }}>
                      负责人：{d.leader_name}
                    </p>
                  )}
                </Card>
              </Col>
            ))}
          </Row>
        </div>
      </section>

      <section className="fy-section" style={{ paddingTop: 0 }}>
        <div className="fy-container">
          <div className="fy-section-head">
            <div>
              <h2>走过的路</h2>
              <div className="sub">社团大事记</div>
            </div>
          </div>
          <div className="fy-card" style={{ padding: "28px 30px" }}>
            <Timeline
              items={HISTORY.map((h) => ({
                color: "#00873C",
                children: (
                  <div>
                    <b style={{ color: "#00873C", marginRight: 10 }}>{h.year}</b>
                    <span style={{ color: "#3a4a40" }}>{h.text}</span>
                  </div>
                ),
              }))}
            />
          </div>
        </div>
      </section>
    </>
  );
}