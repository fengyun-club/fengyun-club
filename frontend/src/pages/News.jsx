import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Empty, Pagination, Segmented, Spin, Tag } from "antd";
import dayjs from "dayjs";
import PageBanner from "../components/PageBanner.jsx";
import client from "../api/client";

const CATS = [
  { label: "全部", value: "" },
  { label: "社团新闻", value: "news" },
  { label: "通知公告", value: "notice" },
  { label: "活动回顾", value: "review" },
  { label: "安全须知", value: "safety" },
  { label: "社庆专题", value: "anniversary" },
];

export default function News() {
  const [list, setList] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [cat, setCat] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    client
      .get("/articles/", { params: { category: cat || undefined, page, page_size: 8 } })
      .then((r) => {
        setList(r.data.results || []);
        setTotal(r.data.count || 0);
      })
      .finally(() => setLoading(false));
  }, [cat, page]);

  return (
    <>
      <PageBanner title="新闻公告" desc="招新、训练、安全与社庆动态" />
      <section className="fy-section">
        <div className="fy-container">
          <Segmented
            options={CATS}
            value={cat}
            onChange={(v) => {
              setCat(v);
              setPage(1);
            }}
            style={{ marginBottom: 24 }}
          />

          <Spin spinning={loading}>
            {list.length === 0 ? (
              <Empty description="暂无内容" style={{ padding: "60px 0" }} />
            ) : (
              <div className="fy-card" style={{ padding: "6px 24px" }}>
                {list.map((a) => (
                  <div key={a.id} style={{ padding: "20px 0", borderBottom: "1px solid #eef3ef" }}>
                    <div style={{ display: "flex", gap: 10, alignItems: "center", marginBottom: 8 }}>
                      {a.is_pinned && <Tag color="gold">置顶</Tag>}
                      <Tag color="green">{a.category_display}</Tag>
                      <span style={{ color: "#8a9a90", fontSize: 13 }}>
                        {dayjs(a.published_at || a.created_at).format("YYYY-MM-DD")}
                      </span>
                      <span style={{ color: "#b3c0b7", fontSize: 12 }}>阅读 {a.views}</span>
                    </div>
                    <Link to={`/news/${a.id}`} style={{ fontSize: 18, fontWeight: 600 }}>
                      {a.title}
                    </Link>
                    <p style={{ color: "#6b7d72", margin: "8px 0 0", lineHeight: 1.8 }}>{a.summary}</p>
                  </div>
                ))}
              </div>
            )}
          </Spin>

          <div style={{ textAlign: "center", marginTop: 28 }}>
            <Pagination current={page} total={total} pageSize={8} showSizeChanger={false} onChange={setPage} />
          </div>
        </div>
      </section>
    </>
  );
}