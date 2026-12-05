import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Card, Col, Progress, Row, Statistic, Table, Tag } from "antd";
import client from "../api/client";
import dayjs from "dayjs";

export default function Dashboard() {
  const [stats, setStats] = useState({});
  const [gear, setGear] = useState({});
  const [overdue, setOverdue] = useState([]);
  const [apps, setApps] = useState([]);

  useEffect(() => {
    client.get("/members/summary/").then((r) => setStats(r.data)).catch(() => {});
    client.get("/gears/summary/").then((r) => setGear(r.data)).catch(() => {});
    client
      .get("/gear-loans/?overdue=1&page_size=5")
      .then((r) => setOverdue(r.data.results || []))
      .catch(() => {});
    client
      .get("/applications/?status=pending&page_size=5")
      .then((r) => setApps(r.data.results || []))
      .catch(() => {});
  }, []);

  const total = gear.total || 0;
  const avail = gear.available || 0;
  const usage = total ? Math.round(((total - avail) / total) * 100) : 0;

  return (
    <>
      <Row gutter={[16, 16]}>
        <Col xs={12} lg={6}>
          <Card variant="borderless">
            <Statistic title="在册社员" value={stats.total || 0} valueStyle={{ color: "#00873C" }} />
          </Card>
        </Col>
        <Col xs={12} lg={6}>
          <Card variant="borderless">
            <Statistic title="装备总数" value={total} suffix="件" />
          </Card>
        </Col>
        <Col xs={12} lg={6}>
          <Card variant="borderless">
            <Statistic
              title="在借装备"
              value={gear.borrowed_orders || 0}
              suffix="单"
              valueStyle={{ color: gear.overdue_orders ? "#d4380d" : undefined }}
            />
          </Card>
        </Col>
        <Col xs={12} lg={6}>
          <Card variant="borderless">
            <Statistic
              title="待审批入社"
              value={apps.length}
              valueStyle={{ color: apps.length ? "#d48806" : undefined }}
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col xs={24} lg={12}>
          <Card title="装备使用率" variant="borderless">
            <Progress
              percent={usage}
              strokeColor="#00873C"
              format={() => `${total - avail}/${total} 件在借`}
            />
            <p style={{ color: "#6b7d72", marginBottom: 0 }}>
              超期未还 {gear.overdue_orders || 0} 单，请后勤部及时催还。
            </p>
          </Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card title="部门人数" variant="borderless">
            {(stats.by_department || []).map((d) => (
              <div key={d.name} style={{ display: "flex", justifyContent: "space-between", padding: "6px 0" }}>
                <span>{d.name || "未分配"}</span>
                <b style={{ color: "#00873C" }}>{d.c} 人</b>
              </div>
            ))}
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col xs={24} lg={12}>
          <Card title="超期未还装备" variant="borderless" extra={<Link to="/admin/gear">去处理</Link>}>
            <Table
              rowKey="id"
              size="small"
              pagination={false}
              dataSource={overdue}
              locale={{ emptyText: "没有超期记录，很好" }}
              columns={[
                { title: "装备", dataIndex: "gear_name" },
                { title: "借用人", dataIndex: "user_name" },
                {
                  title: "应还日期",
                  dataIndex: "due_date",
                  render: (v) => <Tag color="red">{dayjs(v).format("MM-DD")}</Tag>,
                },
              ]}
            />
          </Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card title="待审批入社申请" variant="borderless" extra={<Link to="/admin/applications">去审批</Link>}>
            <Table
              rowKey="id"
              size="small"
              pagination={false}
              dataSource={apps}
              locale={{ emptyText: "暂无待审批申请" }}
              columns={[
                { title: "姓名", dataIndex: "name" },
                { title: "学号", dataIndex: "student_id" },
                { title: "意向部门", dataIndex: "department_name" },
                { title: "提交", dataIndex: "created_at", render: (v) => dayjs(v).format("MM-DD") },
              ]}
            />
          </Card>
        </Col>
      </Row>
    </>
  );
}