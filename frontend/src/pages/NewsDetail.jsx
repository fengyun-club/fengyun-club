import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Breadcrumb, Spin, Tag } from "antd";
import dayjs from "dayjs";
import client from "../api/client";

export default function NewsDetail() {
  const { id } = useParams();
  const [data, setData] = useState(null);

  useEffect(() => {
    client.get(`/articles/${id}/`).then((r) => setData(r.data)).catch(() => {});
  }, [id]);

  if (!data) {
    return (
      <div style={{ padding: "120px 0", textAlign: "center" }}>
        <Spin size="large" />
      </div>
    );
  }

  return (
    <section className="fy-section">
      <div className="fy-container" style={{ maxWidth: 860 }}>
        <Breadcrumb
          items={[{ title: <Link to="/">首页</Link> }, { title: <Link to="/news">新闻公告</Link> }, { title: "正文" }]}
        />
        <h1 style={{ margin: "22px 0 12px", fontSize: 30, lineHeight: 1.4 }}>{data.title}</h1>
        <div style={{ display: "flex", gap: 12, color: "#8a9a90", fontSize: 13, marginBottom: 26 }}>
          <Tag color="green">{data.category_display}</Tag>
          <span>{dayjs(data.published_at || data.created_at).format("YYYY-MM-DD HH:mm")}</span>
          <span>{data.author_name || "峰云社"}</span>
          <span>阅读 {data.views}</span>
        </div>
        <div className="fy-card" style={{ padding: "30px 34px" }}>
          <div
            style={{ lineHeight: 2.1, fontSize: 15.5, color: "#2f3f35" }}
            dangerouslySetInnerHTML={{ __html: data.content }}
          />
        </div>
        <div style={{ marginTop: 22 }}>
          <Link to="/news">← 返回列表</Link>
        </div>
      </div>
    </section>
  );
}