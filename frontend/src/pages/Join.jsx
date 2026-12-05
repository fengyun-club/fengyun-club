import { useEffect, useState } from "react";
import { Button, Col, Form, Input, Result, Row, Select, message } from "antd";
import PageBanner from "../components/PageBanner.jsx";
import client, { errMsg } from "../api/client";

export default function Join() {
  const [depts, setDepts] = useState([]);
  const [done, setDone] = useState(false);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    client.get("/departments/").then((r) => setDepts(r.data.results || r.data)).catch(() => {});
  }, []);

  const submit = async (values) => {
    setLoading(true);
    try {
      await client.post("/applications/", values);
      setDone(true);
    } catch (e) {
      message.error(errMsg(e));
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <PageBanner title="加入我们" desc="不限年级与专业，愿意上山就行" />

      <section className="fy-section">
        <div className="fy-container" style={{ maxWidth: 820 }}>
          {done ? (
            <Result
              status="success"
              title="申请已提交"
              subTitle="管理员会尽快审批，通过后学号即账号，初始密码由管理员告知。"
              extra={
                <Button type="primary" href="/">
                  返回首页
                </Button>
              }
            />
          ) : (
            <div className="fy-card" style={{ padding: 32 }}>
              <h2 style={{ marginTop: 0 }}>入社申请表</h2>
              <p style={{ color: "#6b7d72", lineHeight: 1.9 }}>
                填写真实信息便于审批与保险登记。户外活动有风险，
                请如实说明身体情况与既往户外经历。
              </p>

              <Form layout="vertical" onFinish={submit} requiredMark="optional">
                <Row gutter={16}>
                  <Col xs={24} sm={12}>
                    <Form.Item name="name" label="姓名" rules={[{ required: true, message: "请填写姓名" }]}>
                      <Input />
                    </Form.Item>
                  </Col>
                  <Col xs={24} sm={12}>
                    <Form.Item
                      name="student_id"
                      label="学号"
                      rules={[{ required: true, message: "请填写学号" }, { len: 10, message: "学号通常为 10 位" }]}
                    >
                      <Input />
                    </Form.Item>
                  </Col>
                  <Col xs={24} sm={12}>
                    <Form.Item name="college" label="学院">
                      <Input />
                    </Form.Item>
                  </Col>
                  <Col xs={24} sm={12}>
                    <Form.Item name="grade" label="年级">
                      <Input placeholder="如 2025 级" />
                    </Form.Item>
                  </Col>
                  <Col xs={24} sm={12}>
                    <Form.Item
                      name="phone"
                      label="手机号"
                      rules={[{ required: true, message: "请填写手机号" }]}
                    >
                      <Input />
                    </Form.Item>
                  </Col>
                  <Col xs={24} sm={12}>
                    <Form.Item name="email" label="邮箱" rules={[{ type: "email", message: "邮箱格式不正确" }]}>
                      <Input />
                    </Form.Item>
                  </Col>
                  <Col xs={24}>
                    <Form.Item name="department_pref" label="意向部门">
                      <Select
                        placeholder="不确定也可以先空着"
                        allowClear
                        options={depts.map((d) => ({ label: d.name, value: d.id }))}
                      />
                    </Form.Item>
                  </Col>
                  <Col xs={24}>
                    <Form.Item name="outdoor_exp" label="户外经历">
                      <Input.TextArea rows={2} placeholder="走过的线路、跑量、体能情况" />
                    </Form.Item>
                  </Col>
                  <Col xs={24}>
                    <Form.Item name="reason" label="为什么想加入">
                      <Input.TextArea rows={3} />
                    </Form.Item>
                  </Col>
                </Row>
                <Button type="primary" htmlType="submit" size="large" loading={loading} block>
                  提交申请
                </Button>
              </Form>
            </div>
          )}
        </div>
      </section>
    </>
  );
}