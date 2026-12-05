import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Alert, Button, Card, Col, Empty, Row, Space, Spin, Statistic, Tag, Typography, message,
} from "antd";
import {
  CalendarOutlined, EnvironmentOutlined, FileTextOutlined, FlagOutlined,
  ReloadOutlined, SettingOutlined, TableOutlined, TeamOutlined, ThunderboltOutlined,
  ToolOutlined, UserAddOutlined, AccountBookOutlined, AppstoreOutlined,
} from "@ant-design/icons";
import client, { errMsg } from "../api/client";
import { useAuth } from "../context/AuthContext.jsx";

const ICONS = {
  flag: <FlagOutlined />,
  environment: <EnvironmentOutlined />,
  tool: <ToolOutlined />,
  thunderbolt: <ThunderboltOutlined />,
  team: <TeamOutlined />,
  "user-add": <UserAddOutlined />,
  "file-text": <FileTextOutlined />,
  "account-book": <AccountBookOutlined />,
  table: <TableOutlined />,
  calendar: <CalendarOutlined />,
  appstore: <AppstoreOutlined />,
};

export default function Workbench() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  const load = () => {
    setLoading(true);
    client
      .get("/workbench/")
      .then((r) => setData(r.data))
      .catch((e) => message.error(errMsg(e, "工作台加载失败")))
      .finally(() => setLoading(false));
  };

  useEffect(load, []);

  if (loading) {
    return (
      <div style={{ padding: "80px 0", textAlign: "center" }}>
        <Spin size="large" />
      </div>
    );
  }

  const departments = data?.departments || [];
  const todos = data?.todos || [];
  const isAdmin = user?.role === "admin";

  return (
    <div>
      <div className="fy-wb-hero">
        <div>
          <div className="fy-wb-hello">
            {user?.display_name}，{greeting()}
          </div>
          <div className="fy-wb-sub">
            {departments.length
              ? `你在 ${departments.map((d) => d.name).join("、")}，这里是这几个部门这周要干的事`
              : "你还没有归属部门，找社长把你加进外联部、训练部之类的组里"}
          </div>
        </div>
        <Space>
          <Button icon={<ReloadOutlined />} onClick={load}>
            刷新
          </Button>
          {isAdmin && (
            <Button type="primary" icon={<SettingOutlined />} onClick={() => navigate("/admin/departments")}>
              配置部门模块
            </Button>
          )}
        </Space>
      </div>

      <Card
        title="本周该做什么"
        size="small"
        style={{ marginBottom: 18 }}
        extra={<span className="fy-muted">来自各模块的待办汇总</span>}
      >
        {todos.length === 0 ? (
          <Empty description="暂时没有待办，可以去装几个模块" image={Empty.PRESENTED_IMAGE_SIMPLE} />
        ) : (
          <Space direction="vertical" style={{ width: "100%" }} size={8}>
            {todos.map((t, idx) => (
              <Alert
                key={`${t.module}-${idx}`}
                type={t.level === "warning" ? "warning" : "info"}
                showIcon
                message={
                  <Space>
                    <span>{t.title}</span>
                    <Tag>{t.department}</Tag>
                  </Space>
                }
                action={
                  t.url ? (
                    <Button size="small" type="link" onClick={() => navigate(t.url)}>
                      去处理
                    </Button>
                  ) : null
                }
              />
            ))}
          </Space>
        )}
      </Card>

      {departments.length === 0 && (
        <Card>
          <Empty description="没有可显示的部门" />
        </Card>
      )}

      {departments.map((dept) => (
        <Card
          key={dept.id}
          className="fy-wb-dept"
          title={
            <Space>
              <span>{dept.name}</span>
              {user?.role === "admin" ? (
                <Tag color="green">管理员</Tag>
              ) : (
                dept.is_manager && <Tag color="green">我是负责人</Tag>
              )}
              {dept.leader_name && <span className="fy-muted">负责人：{dept.leader_name}</span>}
            </Space>
          }
          extra={
            dept.is_manager ? (
              <Button
                size="small"
                icon={<SettingOutlined />}
                onClick={() => navigate(`/admin/departments?dept=${dept.id}`)}
              >
                配置模块
              </Button>
            ) : null
          }
          style={{ marginBottom: 18 }}
        >
          {dept.modules.length === 0 && dept.schemas.length === 0 ? (
            <Empty
              description={dept.is_manager ? "这个部门还没装模块，点右上角配置" : "这个部门还没装模块"}
              image={Empty.PRESENTED_IMAGE_SIMPLE}
            />
          ) : (
            <Row gutter={[14, 14]}>
              {dept.modules.map((m) => (
                <Col xs={24} sm={12} lg={8} key={`${dept.id}-${m.key}`}>
                  <div
                    className={`fy-module-card ${m.url ? "" : "is-disabled"}`}
                    onClick={() => m.url && navigate(m.url)}
                  >
                    <div className="fy-module-icon">{ICONS[m.icon] || <AppstoreOutlined />}</div>
                    <div>
                      <div className="fy-module-name">{m.name}</div>
                      <div className="fy-module-desc">{m.desc || "—"}</div>
                      {!m.url && <div className="fy-module-tip">即将上线</div>}
                    </div>
                  </div>
                </Col>
              ))}

              {dept.schemas.map((s) => (
                <Col xs={24} sm={12} lg={8} key={`schema-${s.id}`}>
                  <div className="fy-module-card" onClick={() => navigate(`/admin/records/${s.id}`)}>
                    <div className="fy-module-icon">
                      <TableOutlined />
                    </div>
                    <div>
                      <div className="fy-module-name">
                        {s.name}
                        {s.pending > 0 && <Tag color="gold" style={{ marginLeft: 6 }}>待处理 {s.pending}</Tag>}
                      </div>
                      <div className="fy-module-desc">{s.intro || `共 ${s.count} 条记录`}</div>
                    </div>
                  </div>
                </Col>
              ))}
            </Row>
          )}
        </Card>
      ))}

      <Row gutter={[14, 14]}>
        <Col xs={24} sm={8}>
          <Card size="small">
            <Statistic title="我的部门" value={departments.length} />
          </Card>
        </Col>
        <Col xs={24} sm={8}>
          <Card size="small">
            <Statistic title="可用模块" value={departments.reduce((n, d) => n + d.modules.length, 0)} />
          </Card>
        </Col>
        <Col xs={24} sm={8}>
          <Card size="small">
            <Statistic title="待办事项" value={todos.length} />
          </Card>
        </Col>
      </Row>

      <Typography.Paragraph className="fy-muted" style={{ marginTop: 16, fontSize: 12.5 }}>
        工作台只显示你所在部门装的模块；需要新功能就找部门负责人去「部门与模块」里装一个，
        或者自己建一张记录表。
      </Typography.Paragraph>
    </div>
  );
}

function greeting() {
  const h = new Date().getHours();
  if (h < 6) return "还没睡？";
  if (h < 11) return "早上好";
  if (h < 14) return "中午好";
  if (h < 18) return "下午好";
  return "晚上好";
}