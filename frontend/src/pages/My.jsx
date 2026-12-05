import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import {
  Alert, Button, Card, Col, DatePicker, Empty, Form, Input, InputNumber, Modal, Row,
  Select, Statistic, Table, Tabs, Tag, message,
} from "antd";
import { LockOutlined } from "@ant-design/icons";
import dayjs from "dayjs";
import client, { errMsg } from "../api/client";
import { useAuth } from "../context/AuthContext.jsx";

const KIND_OPTIONS = [
  { label: "冬训打卡", value: "winter" },
  { label: "体能测试", value: "fitness" },
  { label: "日常训练", value: "training" },
  { label: "其他", value: "other" },
];

const REG_STATUS = {
  pending: ["待审核", "default"],
  approved: ["报名成功", "green"],
  waitlist: ["候补中", "orange"],
  checked_in: ["已签到", "blue"],
  cancelled: ["已取消", "default"],
};

export default function My() {
  const { user, logout } = useAuth();
  const [acts, setActs] = useState([]);
  const [loans, setLoans] = useState([]);
  const [logs, setLogs] = useState([]);
  const [open, setOpen] = useState(false);
  const [pwdOpen, setPwdOpen] = useState(false);
  const [form] = Form.useForm();
  const [pwdForm] = Form.useForm();
  const navigate = useNavigate();
  const [params] = useSearchParams();

  useEffect(() => {
    // 首次登录（审批建号）或从登录页跳转过来时，直接打开改密框
    if (params.get("pwd") === "1" || user?.must_change_password) {
      setPwdOpen(true);
    }
  }, [params, user?.must_change_password]);

  const load = () => {
    client.get("/activities/mine/").then((r) => setActs(r.data)).catch(() => {});
    client.get("/gear-loans/").then((r) => setLoans(r.data.results || r.data)).catch(() => {});
    client.get("/training-logs/").then((r) => setLogs(r.data.results || r.data)).catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const addLog = async (values) => {
    try {
      await client.post("/training-logs/", {
        ...values,
        date: values.date.format("YYYY-MM-DD"),
      });
      message.success("已记录");
      setOpen(false);
      form.resetFields();
      load();
    } catch (e) {
      message.error(errMsg(e));
    }
  };

  const changePwd = async (values) => {
    try {
      await client.post("/auth/change-password/", {
        old_password: values.old_password,
        new_password: values.new_password,
      });
      message.success("密码已修改，请用新密码重新登录");
      setPwdOpen(false);
      pwdForm.resetFields();
      logout();
      navigate("/login", { replace: true });
    } catch (e) {
      message.error(errMsg(e, "修改失败"));
    }
  };

  return (
    <section className="fy-section">
      <div className="fy-container">
        {user?.must_change_password && (
          <Alert
            type="warning"
            showIcon
            style={{ marginBottom: 16 }}
            message="你还未修改初始密码"
            description="初始密码由管理员分配，为账号安全请立即修改。"
            action={
              <Button size="small" onClick={() => setPwdOpen(true)}>
                去修改
              </Button>
            }
          />
        )}
        <Row gutter={[18, 18]} style={{ marginBottom: 26 }}>
          <Col xs={12} sm={6}>
            <Card variant="borderless">
              <Statistic title="活动积分" value={user?.points ?? 0} valueStyle={{ color: "#00873C" }} />
            </Card>
          </Col>
          <Col xs={12} sm={6}>
            <Card variant="borderless">
              <Statistic title="报名活动" value={acts.length} />
            </Card>
          </Col>
          <Col xs={12} sm={6}>
            <Card variant="borderless">
              <Statistic title="借出中装备" value={loans.filter((l) => l.status === "borrowed").length} />
            </Card>
          </Col>
          <Col xs={12} sm={6}>
            <Card variant="borderless">
              <Statistic title="训练记录" value={logs.length} />
            </Card>
          </Col>
        </Row>

        <div className="fy-my-bar">
          <div className="fy-my-id">
            <strong>{user?.display_name}</strong>
            <span>
              {user?.student_id || "—"} · {user?.department_name || "未分配部门"}
              {user?.position ? ` · ${user.position}` : ""}
            </span>
          </div>
          <Button icon={<LockOutlined />} onClick={() => setPwdOpen(true)}>
            修改密码
          </Button>
        </div>

        <div className="fy-card" style={{ padding: "10px 24px 24px" }}>
          <Tabs
            defaultActiveKey="acts"
            items={[
              {
                key: "acts",
                label: "我的活动",
                children: (
                  <Table
                    rowKey="id"
                    size="middle"
                    pagination={false}
                    dataSource={acts}
                    locale={{ emptyText: <Empty description="还没有报名活动" /> }}
                    columns={[
                      {
                        title: "活动",
                        dataIndex: "title",
                        render: (t, r) => <Link to={`/activities/${r.id}`}>{t}</Link>,
                      },
                      {
                        title: "时间",
                        dataIndex: "start_time",
                        render: (v) => dayjs(v).format("YYYY-MM-DD HH:mm"),
                      },
                      { title: "地点", dataIndex: "location" },
                      {
                        title: "状态",
                        dataIndex: "status_display",
                        render: (v) => <Tag color="green">{v}</Tag>,
                      },
                    ]}
                  />
                ),
              },
              {
                key: "loans",
                label: "装备借还",
                children: (
                  <Table
                    rowKey="id"
                    size="middle"
                    pagination={false}
                    dataSource={loans}
                    locale={{ emptyText: <Empty description="没有借还记录" /> }}
                    columns={[
                      { title: "装备", dataIndex: "gear_name" },
                      { title: "数量", dataIndex: "quantity" },
                      { title: "借出", dataIndex: "borrow_date" },
                      { title: "应还", dataIndex: "due_date" },
                      {
                        title: "状态",
                        dataIndex: "status_display",
                        render: (v, r) => (
                          <Tag color={r.is_overdue ? "red" : r.status === "returned" ? "default" : "green"}>
                            {r.is_overdue ? "已超期" : v}
                          </Tag>
                        ),
                      },
                    ]}
                  />
                ),
              },
              {
                key: "logs",
                label: "训练记录",
                children: (
                  <>
                    <div style={{ marginBottom: 12, textAlign: "right" }}>
                      <Button type="primary" onClick={() => setOpen(true)}>
                        记录一次训练
                      </Button>
                    </div>
                    <Table
                      rowKey="id"
                      size="middle"
                      pagination={false}
                      dataSource={logs}
                      locale={{ emptyText: <Empty description="还没有训练记录" /> }}
                      columns={[
                        { title: "日期", dataIndex: "date" },
                        { title: "类型", dataIndex: "kind_display" },
                        { title: "项目", dataIndex: "content" },
                        { title: "距离(km)", dataIndex: "distance_km" },
                        { title: "爬升(m)", dataIndex: "ascent_m" },
                      ]}
                    />
                  </>
                ),
              },
            ]}
          />
        </div>
      </div>

      <Modal title="记录训练" open={open} onCancel={() => setOpen(false)} footer={null}>
        <Form form={form} layout="vertical" onFinish={addLog}>
          <Form.Item name="date" label="日期" rules={[{ required: true, message: "请选择日期" }]}>
            <DatePicker style={{ width: "100%" }} />
          </Form.Item>
          <Form.Item name="kind" label="类型" initialValue="winter">
            <Select options={KIND_OPTIONS} />
          </Form.Item>
          <Form.Item name="content" label="项目" rules={[{ required: true, message: "请填写训练项目" }]}>
            <Input placeholder="如：操场 5 公里 + 负重爬楼" />
          </Form.Item>
          <Row gutter={12}>
            <Col span={8}>
              <Form.Item name="distance_km" label="距离(km)" initialValue={0}>
                <InputNumber min={0} step={0.5} style={{ width: "100%" }} />
              </Form.Item>
            </Col>
            <Col span={8}>
              <Form.Item name="ascent_m" label="爬升(m)" initialValue={0}>
                <InputNumber min={0} style={{ width: "100%" }} />
              </Form.Item>
            </Col>
            <Col span={8}>
              <Form.Item name="duration_min" label="用时(分)" initialValue={0}>
                <InputNumber min={0} style={{ width: "100%" }} />
              </Form.Item>
            </Col>
          </Row>
          <Button type="primary" htmlType="submit" block>
            保存
          </Button>
        </Form>
      </Modal>

      <Modal
        title="修改密码"
        open={pwdOpen}
        onCancel={() => setPwdOpen(false)}
        footer={null}
        destroyOnClose
      >
        <Form form={pwdForm} layout="vertical" onFinish={changePwd}>
          <Form.Item
            name="old_password"
            label="当前密码"
            rules={[{ required: true, message: "请输入当前密码" }]}
          >
            <Input.Password autoComplete="current-password" />
          </Form.Item>
          <Form.Item
            name="new_password"
            label="新密码"
            rules={[
              { required: true, message: "请输入新密码" },
              { min: 8, message: "至少 8 位，建议字母 + 数字" },
            ]}
          >
            <Input.Password autoComplete="new-password" />
          </Form.Item>
          <Form.Item
            name="confirm"
            label="确认新密码"
            dependencies={["new_password"]}
            rules={[
              { required: true, message: "请再次输入新密码" },
              ({ getFieldValue }) => ({
                validator(_, value) {
                  if (!value || getFieldValue("new_password") === value) return Promise.resolve();
                  return Promise.reject(new Error("两次输入的密码不一致"));
                },
              }),
            ]}
          >
            <Input.Password autoComplete="new-password" />
          </Form.Item>
          <Button type="primary" htmlType="submit" block>
            确认修改
          </Button>
          <div className="fy-uploader-tip" style={{ marginTop: 10 }}>
            修改成功后需要用新密码重新登录。
          </div>
        </Form>
      </Modal>
    </section>
  );
}