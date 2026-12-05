import { useEffect, useState } from "react";
import { Col, Empty, Input, Pagination, Row, Segmented, Spin } from "antd";
import PageBanner from "../components/PageBanner.jsx";
import ActivityCard from "../components/ActivityCard.jsx";
import client from "../api/client";

const CATS = [
  { label: "全部", value: "" },
  { label: "徒步", value: "hiking" },
  { label: "露营", value: "camping" },
  { label: "冬训", value: "winter" },
  { label: "攀岩", value: "climbing" },
  { label: "社庆", value: "anniversary" },
];

export default function Activities() {
  const [list, setList] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [cat, setCat] = useState("");
  const [keyword, setKeyword] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    client
      .get("/activities/", { params: { category: cat || undefined, keyword: keyword || undefined, page, page_size: 12 } })
      .then((r) => {
        setList(r.data.results || []);
        setTotal(r.data.count || 0);
      })
      .finally(() => setLoading(false));
  }, [cat, keyword, page]);

  return (
    <>
      <PageBanner title="活动与线路" desc="报名开放中，出发前请如实评估自身体能" />

      <section className="fy-section">
        <div className="fy-container">
          <div
            style={{
              display: "flex",
              gap: 16,
              flexWrap: "wrap",
              justifyContent: "space-between",
              marginBottom: 24,
            }}
          >
            <Segmented
              options={CATS}
              value={cat}
              onChange={(v) => {
                setCat(v);
                setPage(1);
              }}
            />
            <Input.Search
              placeholder="搜索活动名称或地点"
              allowClear
              style={{ width: 260 }}
              onSearch={(v) => {
                setKeyword(v);
                setPage(1);
              }}
            />
          </div>

          <Spin spinning={loading}>
            {list.length === 0 ? (
              <Empty description="暂无活动" style={{ padding: "60px 0" }} />
            ) : (
              <Row gutter={[20, 20]}>
                {list.map((a) => (
                  <Col xs={24} sm={12} lg={6} key={a.id}>
                    <ActivityCard activity={a} />
                  </Col>
                ))}
              </Row>
            )}
          </Spin>

          <div style={{ textAlign: "center", marginTop: 32 }}>
            <Pagination
              current={page}
              total={total}
              pageSize={12}
              showSizeChanger={false}
              onChange={setPage}
            />
          </div>
        </div>
      </section>
    </>
  );
}