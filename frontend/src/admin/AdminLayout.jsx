import { useState } from "react";
import { Link, Outlet, useLocation, useNavigate } from "react-router-dom";
import { Avatar, Button, Layout, Menu, Space } from "antd";
import {
  AppstoreOutlined, ApartmentOutlined, DashboardOutlined, FileTextOutlined,
  HomeOutlined, LogoutOutlined, SettingOutlined, TeamOutlined, ToolOutlined,
  UserAddOutlined,
} from "@ant-design/icons";
import { useAuth } from "../context/AuthContext.jsx";

const { Sider, Header, Content } = Layout;

const MENU = [
  { key: "/admin", icon: <AppstoreOutlined />, label: "部门工作台" },
  { key: "/admin/departments", icon: <ApartmentOutlined />, label: "部门与模块" },
  { key: "/admin/dashboard", icon: <DashboardOutlined />, label: "数据看板" },
  { key: "/admin/activities", icon: <SettingOutlined />, label: "活动管理" },
  { key: "/admin/gear", icon: <ToolOutlined />, label: "装备管理" },
  { key: "/admin/members", icon: <TeamOutlined />, label: "社员管理" },
  { key: "/admin/applications", icon: <UserAddOutlined />, label: "入社审批" },
  { key: "/admin/articles", icon: <FileTextOutlined />, label: "内容管理" },
];

export default function AdminLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [collapsed, setCollapsed] = useState(false);

  return (
    <Layout style={{ minHeight: "100vh" }}>
      <Sider
        className="fy-admin-sider"
        collapsible
        collapsed={collapsed}
        onCollapse={setCollapsed}
        width={210}
      >
        <div className="fy-admin-logo">{collapsed ? "峰" : "峰云社 · 管理后台"}</div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[location.pathname]}
          style={{ background: "transparent" }}
          items={MENU.map((m) => ({
            key: m.key,
            icon: m.icon,
            label: <Link to={m.key}>{m.label}</Link>,
          }))}
        />
      </Sider>

      <Layout>
        <Header className="fy-admin-header">
          <Space>
            <Link to="/">
              <HomeOutlined /> 返回前台
            </Link>
          </Space>
          <Space>
            <Avatar size={28} style={{ background: "#00873C" }}>
              {user?.display_name?.[0]}
            </Avatar>
            <span>{user?.display_name}</span>
            <Button
              type="text"
              icon={<LogoutOutlined />}
              onClick={() => {
                logout();
                navigate("/login");
              }}
            >
              退出
            </Button>
          </Space>
        </Header>
        <Content className="fy-admin-content">
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  );
}