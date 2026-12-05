import { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  Alert, Button, Checkbox, Col, Descriptions, Divider, Form, Input, Modal,
  Row, Spin, Tag, message,
} from "antd";
import { CalendarOutlined, EnvironmentOutlined, FlagOutlined, TeamOutlined } from "@ant-design/icons";
import dayjs from "dayjs";
import client, { errMsg } from "../api/client";
import { useAuth } from "../context/AuthContext.jsx";

const CAT_COLOR = {
  hiking: "green", camping: "cyan", winter: "blue", climbing: "orange",
  training: "geekblue", anniversary: "gold", other: "default",
};
const RISK = { low: ["低风险", "green"], medium: ["中风险", "orange"], high: ["高风险", "red"] };

export default function ActivityDetail() {
  const { id } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [open, setOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [form] = Form.useForm();

  const load = useCallback(() => {
    client.get(`/activities/${id}/`).then((r) => setData(r.data)).catch(() => {});
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  if (!data) {
    return (
      <div style={{ padding: "120px 0", textAlign: "center" }}>
        <Spin size="large" />
      </div>
    );
  }

  const reg = data.my_registration;
  const canSignup = data.status === "published" && !reg;
  const regStatusText = {
    pending: "待审核", approved: "报名成功", waitlist: "候补中",
    checked_in: "已签到", cancelled: "已取消", rejected: "未通过",
  };

  const submit = async (values) => {
    setSubmitting(true);
    try {
      const { data: res } = await client.post(`/activities/${id}/signup/`, values);
      message.success(res.detail);
      setOpen(false);
      form.resetFields();
      load();
    } catch (e) {
      message.error(errMsg(e));
    } finally {
      setSubmitting(false);
    }
  };

  const cancel = () => {
    Modal.confirm({
      title: "确认取消报名？",
      content: "取消后名额会让给候补同学。",
      okText: "确认取消",
      okButtonProps: { danger: true },
      onOk: async () => {
        try {
          await client.post(`/activities/${id}/cancel-signup/`);
          message.success("已取消报名");
          load();
        } catch (e) {
          message.error(errMsg(e));
        }
      },
    });
  };

  return (
    <>
      <section
        style={{
          background: "linear-gradient(130deg,#004d26,#00873C)",
          color: "#fff",
          padding: "46px 0 40px",
        }}
      >
        <div className="fy-container">
          <div style={{ display: "flex", gap: 8, marginBottom: 14 }}>
            <Tag color={CAT_COLOR[data.category]}>{data.category_display}</Tag>
            <Tag color={RISK[data.risk_level]?.[1]}>{RISK[data.risk_level]?.[0]}</Tag>
            <Tag>难度 {data.difficulty} 级</Tag>
          </div>
          <h1 style={{ margin: "0 0 12px", fontSize: "clamp(24px,3vw,34px)" }}>{data.title}</h1>
          <div style={{ display: "flex", gap: 22, flexWrap: "wrap", color: "rgba(255,255,255,.85)", fontSize: 14 }}>
            <span><CalendarOutlined /> {dayjs(data.start_time).format("YYYY-MM-DD HH:mm")}</span>
            <span><EnvironmentOutlined /> {data.location || "待定"}</span>
            <span><FlagOutlined /> 集合：{data.gathering || "待通知"}</span>
            <span><TeamOutlined /> {data.approved_count}/{data.capacity} 人</span>
          </div>
        </div>
      </section>

      <section className="fy-section">
        <div className="fy-container">
          <Row gutter={[28, 28]}>
            <Col xs={24} lg={16}>
              <div className="fy-card" style={{ padding: 26 }}>
                {data.summary && (
                  <p style={{ fontSize: 16, color: "#2b4437", lineHeight: 1.9, marginTop: 0 }}>
                    {data.summary}
                  </p>
                )}
                <div
                  style={{ lineHeight: 2, color: "#3a4a40" }}
                  dangerouslySetInnerHTML={{ __html: data.content || "<p>活动详情待补充。</p>" }}
                />

                <Divider />
                <h3>装备要求</h3>
                <p style={{ color: "#3a4a40", lineHeight: 1.9 }}>
                  {data.gear_required || "无特殊要求，建议穿运动鞋。"}
                </p>

                <h3>风险提示</h3>
                <Alert
                  type="warning"
                  showIcon
                  message={data.risk_note || "户外活动存在客观风险，请评估自身体能后报名。"}
                />

                {data.route_detail && (
                  <>
                    <Divider />
                    <h3>线路信息 · {data.route_detail.name}</h3>
                    <Descriptions column={{ xs: 1, sm: 2 }} size="small" bordered>
                      <Descriptions.Item label="地区">{data.route_detail.region}</Descriptions.Item>
                      <Descriptions.Item label="里程">{data.route_detail.distance_km} km</Descriptions.Item>
                      <Descriptions.Item label="累计爬升">{data.route_detail.ascent_m} m</Descriptions.Item>
                      <Descriptions.Item label="最高海拔">{data.route_detail.max_altitude_m} m</Descriptions.Item>
                      <Descriptions.Item label="建议天数">{data.route_detail.days} 天</Descriptions.Item>
                      <Descriptions.Item label="适宜季节">{data.route_detail.season || "四季"}</Descriptions.Item>
                    </Descriptions>
                    <p style={{ marginTop: 12, color: "#6b7d72" }}>{data.route_detail.intro}</p>
                  </>
                )}
              </div>
            </Col>

            <Col xs={24} lg={8}>
              <div className="fy-card" style={{ padding: 24, position: "sticky", top: 88 }}>
                <h3 style={{ marginTop: 0 }}>报名信息</h3>
                <Descriptions column={1} size="small">
                  <Descriptions.Item label="报名截止">
                    {data.signup_deadline ? dayjs(data.signup_deadline).format("MM-DD HH:mm") : "未设置"}
                  </Descriptions.Item>
                  <Descriptions.Item label="人数上限">{data.capacity} 人</Descriptions.Item>
                  <Descriptions.Item label="已通过">{data.approved_count} 人</Descriptions.Item>
                  <Descriptions.Item label="候补">{data.waitlist_count} 人</Descriptions.Item>
                  <Descriptions.Item label="费用">
                    {Number(data.fee) > 0 ? `¥${data.fee}` : "免费"}
                  </Descriptions.Item>
                  <Descriptions.Item label="完赛积分">+{data.points_reward}</Descriptions.Item>
                </Descriptions>

                <Divider style={{ margin: "16px 0" }} />

                {!user ? (
                  <Button type="primary" block onClick={() => navigate("/login")}>
                    登录后报名
                  </Button>
                ) : reg ? (
                  <>
                    <Alert
                      type={reg.status === "waitlist" ? "warning" : "success"}
                      showIcon
                      message={`当前状态：${regStatusText[reg.status] || reg.status}`}
                      style={{ marginBottom: 12 }}
                    />
                    {["pending", "approved", "waitlist"].includes(reg.status) && (
                      <Button danger block onClick={cancel}>
                        取消报名
                      </Button>
                    )}
                  </>
                ) : (
                  <Button type="primary" block disabled={!canSignup} onClick={() => setOpen(true)}>
                    {data.status === "published" ? "立即报名" : "当前不可报名"}
                  </Button>
                )}
                {data.is_full && <p style={{ color: "#c47a12", marginTop: 10, marginBottom: 0 }}>名额已满，报名将进入候补队列。</p>}
              </div>
            </Col>
          </Row>
        </div>
      </section>

      <Modal
        title="活动报名"
        open={open}
        onCancel={() => setOpen(false)}
        footer={null}
        destroyOnClose
      >
        <Form form={form} layout="vertical" onFinish={submit}>
          <Form.Item
            name="emergency_contact"
            label="紧急联系人"
            rules={[{ required: true, message: "请填写紧急联系人" }]}
          >
            <Input placeholder="姓名 / 与本人关系" />
          </Form.Item>
          <Form.Item
            name="emergency_phone"
            label="紧急联系电话"
            rules={[{ required: true, message: "请填写紧急联系电话" }]}
          >
            <Input placeholder="手机号" />
          </Form.Item>
          <Form.Item name="note" label="备注">
            <Input.TextArea rows={2} placeholder="体能情况、饮食禁忌等" />
          </Form.Item>
          {data.need_waiver && (
            <Form.Item
              name="waiver_signed"
              valuePropName="checked"
              rules={[
                {
                  validator: (_, v) =>
                    v ? Promise.resolve() : Promise.reject(new Error("请阅读并同意免责声明")),
                },
              ]}
            >
              <Checkbox>
                我已阅读风险提示，确认自身健康状况适合参加本次活动，并同意免责声明。
              </Checkbox>
            </Form.Item>
          )}
          <Button type="primary" htmlType="submit" block loading={submitting}>
            提交报名
          </Button>
        </Form>
      </Modal>
    </>
  );
}