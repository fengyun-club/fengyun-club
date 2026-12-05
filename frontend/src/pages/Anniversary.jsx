import { useEffect, useState } from "react";
import { Button, Card, Col, Form, Input, List, Row, message } from "antd";
import { HeartOutlined } from "@ant-design/icons";
import dayjs from "dayjs";
import PageBanner from "../components/PageBanner.jsx";
import client, { errMsg } from "../api/client";

export default function Anniversary() {
  const [info, setInfo] = useState(null);
  const [blessings, setBlessings] = useState([]);
  const [form] = Form.useForm();

  const loadBlessings = () =>
    client.get("/blessings/").then((r) => setBlessings(r.data.results || r.data)).catch(() => {});

  useEffect(() => {
    client.get("/overview/").then((r) => setInfo(r.data.anniversary)).catch(() => {});
    loadBlessings();
  }, []);

  const submit = async (values) => {
    try {
      await client.post("/blessings/", values);
      message.success("祝福已提交，审核通过后会展示在这里");
      form.resetFields();
    } catch (e) {
      message.error(errMsg(e));
    }
  };

  return (
    <>
      <PageBanner title="二十三周年社庆" desc="老社员回家，兄弟社团祝福，一起看走过的山" />

      <section className="fy-section">
        <div className="fy-container">
          <div className="fy-anniv" style={{ marginBottom: 30 }}>
            <div>
              <div style={{ letterSpacing: 3, fontSize: 13, color: "#cfe6d8" }}>2026 · 峰云社</div>
              <h2 style={{ color: "#fff", margin: "10px 0 8px", fontSize: 30 }}>
                二十三年，山还在那里
              </h2>
              <p style={{ margin: 0, color: "rgba(255,255,255,.8)", maxWidth: 560 }}>
                {info?.date
                  ? `${dayjs(info.date).format("YYYY 年 MM 月 DD 日")} · 东校区报告厅`
                  : "东校区报告厅"}
                。历届队员分享、影像回顾、兄弟社团祝福视频。
              </p>
            </div>
            <div style={{ textAlign: "center" }}>
              <div className="fy-countdown">{info?.days_left ?? "—"}</div>
              <div style={{ color: "#cfe6d8", fontSize: 13, letterSpacing: 2 }}>天后见</div>
            </div>
          </div>

          <Row gutter={[28, 28]}>
            <Col xs={24} lg={14}>
              <div className="fy-section-head">
                <div>
                  <h2>来自各方的祝福</h2>
                  <div className="sub">兄弟社团、老社员与朋友们</div>
                </div>
              </div>
              <List
                grid={{ gutter: 16, xs: 1, sm: 1, md: 2 }}
                dataSource={blessings}
                locale={{ emptyText: "还没有祝福，来做第一个吧" }}
                renderItem={(item) => (
                  <List.Item>
                    <Card
                      variant="borderless"
                      style={{ height: "100%", borderLeft: "3px solid #00873C" }}
                    >
                      <p style={{ marginTop: 0, lineHeight: 1.9 }}>{item.content}</p>
                      <div style={{ color: "#6b7d72", fontSize: 13 }}>
                        —— {item.name}
                        {item.org ? ` · ${item.org}` : ""}
                      </div>
                    </Card>
                  </List.Item>
                )}
              />
            </Col>

            <Col xs={24} lg={10}>
              <div className="fy-section-head">
                <div>
                  <h2>送上祝福</h2>
                  <div className="sub">审核通过后展示</div>
                </div>
              </div>
              <div className="fy-card" style={{ padding: 24 }}>
                <Form form={form} layout="vertical" onFinish={submit}>
                  <Form.Item name="name" label="称呼" rules={[{ required: true, message: "请填写称呼" }]}>
                    <Input placeholder="你的名字 / 社团名称" />
                  </Form.Item>
                  <Form.Item name="org" label="单位或社团">
                    <Input placeholder="如：中国农业大学互联网协会" />
                  </Form.Item>
                  <Form.Item name="content" label="祝福语">
                    <Input.TextArea rows={3} placeholder="写点什么给峰云社" />
                  </Form.Item>
                  <Form.Item
                    name="video_url"
                    label="祝福视频链接"
                    rules={[{ type: "url", message: "请输入合法的链接" }]}
                  >
                    <Input placeholder="B 站 / 网盘链接，可选" />
                  </Form.Item>
                  <Button type="primary" htmlType="submit" icon={<HeartOutlined />} block>
                    提交祝福
                  </Button>
                </Form>
              </div>
            </Col>
          </Row>
        </div>
      </section>
    </>
  );
}