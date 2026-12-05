import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import { Avatar, Button, Dropdown, Space } from "antd";
import { DownOutlined, UserOutlined } from "@ant-design/icons";
import { useAuth } from "../context/AuthContext.jsx";

const NAV = [
  { to: "/", label: "首页", end: true },
  { to: "/about", label: "社团简介" },
  { to: "/activities", label: "活动与线路" },
  { to: "/news", label: "新闻公告" },
  { to: "/gallery", label: "活动相册" },
  { to: "/anniversary", label: "23 周年社庆" },
  { to: "/join", label: "加入我们" },
];

export default function SiteLayout() {
  const { user, logout, isOfficer } = useAuth();
  const navigate = useNavigate();

  const menuItems = [
    { key: "my", label: <Link to="/my">个人中心</Link> },
    ...(isOfficer
      ? [{ key: "admin", label: <Link to="/admin">管理后台</Link> }]
      : []),
    { key: "logout", label: "退出登录", danger: true },
  ];

  return (
    <>
      <header className="fy-header">
        <div className="fy-container fy-header-inner">
          <Link to="/" className="fy-brand">
            <img src="/cau-logo.png" alt="中国农业大学" className="fy-brand-logo" />
            <div className="fy-brand-text">
              <strong>峰云社</strong>
              <span>中国农业大学 · CAU</span>
            </div>
          </Link>

          <nav className="fy-nav">
            {NAV.map((item) => (
              <NavLink key={item.to} to={item.to} end={item.end}>
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="fy-header-actions">
            {user ? (
              <Dropdown
                menu={{
                  items: menuItems,
                  onClick: ({ key }) => {
                    if (key === "logout") {
                      logout();
                      navigate("/");
                    }
                  },
                }}
              >
                <Space style={{ cursor: "pointer" }}>
                  <Avatar size={30} icon={<UserOutlined />} style={{ background: "#00873C" }} />
                  <span style={{ fontSize: 14 }}>{user.display_name}</span>
                  <DownOutlined style={{ fontSize: 10 }} />
                </Space>
              </Dropdown>
            ) : (
              <>
                <Button type="text" onClick={() => navigate("/login")}>
                  登录
                </Button>
                <Button type="primary" onClick={() => navigate("/join")}>
                  申请入社
                </Button>
              </>
            )}
          </div>
        </div>
      </header>

      <main>
        <Outlet />
      </main>

      <footer className="fy-footer">
        <div className="fy-container">
          <div className="fy-footer-inner">
            <div>
              <h4>中国农业大学峰云社</h4>
              <p style={{ lineHeight: 1.9, margin: 0, fontSize: 13.5 }}>
                成立于 2003 年，以徒步、露营、冬训、攀岩为主要活动方向的户外运动社团。
                <br />
                二十三年来，我们把周末交给山野，把队友交给彼此。
              </p>
            </div>
            <div>
              <h4>快速入口</h4>
              <Space direction="vertical" size={8} style={{ fontSize: 13.5 }}>
                <Link to="/activities">活动报名</Link>
                <Link to="/join">入社申请</Link>
                <Link to="/anniversary">社庆专题</Link>
                <Link to="/login">社员登录</Link>
              </Space>
            </div>
            <div>
              <h4>联系我们</h4>
              <Space direction="vertical" size={8} style={{ fontSize: 13.5 }}>
                <span>中国农业大学东校区</span>
                <span>邮箱：fengyun@cau.edu.cn</span>
                <span>微信公众号：CAU 峰云社</span>
              </Space>
            </div>
          </div>
          <div className="fy-footer-bottom">
            <span>© {new Date().getFullYear()} 中国农业大学峰云社 · 仅用于社团内部管理与对外展示</span>
            <span>本站为社团自建系统，与学校官方无关</span>
          </div>
        </div>
      </footer>
    </>
  );
}