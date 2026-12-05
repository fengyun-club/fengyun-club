import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Button, Form, Input, Space, message } from "antd";
import { LockOutlined, SafetyOutlined, UserOutlined } from "@ant-design/icons";
import client, { errMsg } from "../api/client";
import { useAuth } from "../context/AuthContext.jsx";

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [captcha, setCaptcha] = useState({ key: "", image: "" });
  const [loading, setLoading] = useState(false);
  const [form] = Form.useForm();

  const refreshCaptcha = async () => {
    const { data } = await client.get("/auth/captcha/");
    setCaptcha(data);
  };

  useEffect(() => {
    refreshCaptcha();
  }, []);

  const submit = async (values) => {
    setLoading(true);
    try {
      const user = await login({ ...values, captcha_key: captcha.key });
      message.success(`欢迎回来，${user.display_name}`);
      const next = params.get("next") || (["admin", "officer"].includes(user.role) ? "/admin" : "/my");
      if (user.must_change_password) {
        message.warning("这是初始密码，请先修改后再使用系统");
        navigate("/my?pwd=1", { replace: true });
        return;
      }
      navigate(next, { replace: true });
    } catch (e) {
      message.error(errMsg(e, "登录失败"));
      refreshCaptcha();
      form.setFieldValue("captcha_code", "");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fy-login-wrap">
      <div className="fy-login-side">
        <svg
          viewBox="0 0 600 300"
          style={{ position: "absolute", bottom: 0, left: 0, opacity: 0.16 }}
        >
          <path d="M0 300 L120 120 L210 220 L330 60 L440 210 L520 130 L600 240 L600 300 Z" fill="#fff" />
        </svg>
        <div style={{ position: "relative", zIndex: 2 }}>
          <img src="/cau-logo.png" alt="中国农业大学" style={{ height: 74, marginBottom: 18 }} />
          <div style={{ letterSpacing: 6, fontSize: 13, color: "#cfe6d8" }}>
            CHINA AGRICULTURAL UNIVERSITY
          </div>
          <h2>峰云社</h2>
          <p style={{ lineHeight: 2, color: "rgba(255,255,255,.82)", maxWidth: 380 }}>
            社务管理系统 · 活动报名、装备借还、训练打卡与社员管理。
            登录后可查看自己的报名与借还记录。
          </p>
        </div>
      </div>

      <div className="fy-login-form">
        <div style={{ maxWidth: 360, width: "100%", margin: "0 auto" }}>
          <h2 style={{ marginBottom: 6 }}>社员登录</h2>
          <p style={{ color: "#6b7d72", marginTop: 0 }}>账号为学号，初始密码由管理员提供</p>

          <Form form={form} layout="vertical" onFinish={submit} style={{ marginTop: 26 }}>
            <Form.Item name="username" rules={[{ required: true, message: "请输入账号" }]}>
              <Input size="large" prefix={<UserOutlined />} placeholder="学号 / 账号" />
            </Form.Item>
            <Form.Item name="password" rules={[{ required: true, message: "请输入密码" }]}>
              <Input.Password size="large" prefix={<LockOutlined />} placeholder="密码" />
            </Form.Item>
            <Form.Item
              name="captcha_code"
              rules={[{ required: true, message: "请输入验证码" }]}
            >
              <Space.Compact style={{ width: "100%" }}>
                <Input
                  size="large"
                  prefix={<SafetyOutlined />}
                  placeholder="图形验证码"
                  style={{ width: "calc(100% - 128px)" }}
                />
                {captcha.image && (
                  <img
                    src={captcha.image}
                    alt="验证码"
                    className="fy-captcha-img"
                    style={{ height: 40, marginLeft: 8 }}
                    onClick={refreshCaptcha}
                    title="点击换一张"
                  />
                )}
              </Space.Compact>
            </Form.Item>

            <Button type="primary" size="large" htmlType="submit" block loading={loading}>
              登录
            </Button>
          </Form>

          <div style={{ marginTop: 20, display: "flex", justifyContent: "space-between", fontSize: 13 }}>
            <Link to="/join">还没有账号？申请入社</Link>
            <Link to="/">返回首页</Link>
          </div>
        </div>
      </div>
    </div>
  );
}