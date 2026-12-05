import { Routes, Route, Navigate, useLocation } from "react-router-dom";
import { Result, Spin } from "antd";
import SiteLayout from "./components/SiteLayout.jsx";
import Home from "./pages/Home.jsx";
import About from "./pages/About.jsx";
import Activities from "./pages/Activities.jsx";
import ActivityDetail from "./pages/ActivityDetail.jsx";
import News from "./pages/News.jsx";
import NewsDetail from "./pages/NewsDetail.jsx";
import Gallery from "./pages/Gallery.jsx";
import Anniversary from "./pages/Anniversary.jsx";
import Join from "./pages/Join.jsx";
import Login from "./pages/Login.jsx";
import My from "./pages/My.jsx";
import AdminLayout from "./admin/AdminLayout.jsx";
import Dashboard from "./admin/Dashboard.jsx";
import Members from "./admin/Members.jsx";
import ActivitiesAdmin from "./admin/ActivitiesAdmin.jsx";
import GearAdmin from "./admin/GearAdmin.jsx";
import ArticlesAdmin from "./admin/ArticlesAdmin.jsx";
import ApplicationsAdmin from "./admin/ApplicationsAdmin.jsx";
import Workbench from "./admin/Workbench.jsx";
import Departments from "./admin/Departments.jsx";
import Records from "./admin/Records.jsx";
import { useAuth } from "./context/AuthContext.jsx";

function RequireAuth({ children, role }) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div style={{ padding: "120px 0", textAlign: "center" }}>
        <Spin size="large" />
      </div>
    );
  }
  if (!user) {
    return <Navigate to={`/login?next=${encodeURIComponent(location.pathname)}`} replace />;
  }
  if (role === "officer" && !["admin", "officer"].includes(user.role)) {
    return <Result status="403" title="无权访问" subTitle="该页面仅对社员干部开放" />;
  }
  return children;
}

export default function App() {
  return (
    <Routes>
      <Route element={<SiteLayout />}>
        <Route index element={<Home />} />
        <Route path="about" element={<About />} />
        <Route path="activities" element={<Activities />} />
        <Route path="activities/:id" element={<ActivityDetail />} />
        <Route path="news" element={<News />} />
        <Route path="news/:id" element={<NewsDetail />} />
        <Route path="gallery" element={<Gallery />} />
        <Route path="anniversary" element={<Anniversary />} />
        <Route path="join" element={<Join />} />
        <Route
          path="my"
          element={
            <RequireAuth>
              <My />
            </RequireAuth>
          }
        />
        <Route path="*" element={<Result status="404" title="页面走丢了" />} />
      </Route>

      <Route path="/login" element={<Login />} />

      <Route
        path="/admin"
        element={
          <RequireAuth role="officer">
            <AdminLayout />
          </RequireAuth>
        }
      >
        <Route index element={<Workbench />} />
        <Route path="dashboard" element={<Dashboard />} />
        <Route path="departments" element={<Departments />} />
        <Route path="records" element={<Records />} />
        <Route path="records/:schemaId" element={<Records />} />
        <Route path="members" element={<Members />} />
        <Route path="activities" element={<ActivitiesAdmin />} />
        <Route path="gear" element={<GearAdmin />} />
        <Route path="articles" element={<ArticlesAdmin />} />
        <Route path="applications" element={<ApplicationsAdmin />} />
      </Route>
    </Routes>
  );
}