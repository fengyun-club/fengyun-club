import { useEffect, useState } from "react";
import { Col, Empty, Image, Modal, Row, Spin } from "antd";
import dayjs from "dayjs";
import PageBanner from "../components/PageBanner.jsx";
import client from "../api/client";

export default function Gallery() {
  const [albums, setAlbums] = useState([]);
  const [loading, setLoading] = useState(true);
  const [detail, setDetail] = useState(null);

  useEffect(() => {
    client
      .get("/albums/")
      .then((r) => setAlbums(r.data.results || r.data))
      .finally(() => setLoading(false));
  }, []);

  const open = async (album) => {
    const { data } = await client.get(`/albums/${album.id}/`);
    setDetail(data);
  };

  return (
    <>
      <PageBanner title="活动相册" desc="那些风大的日子，和一起走的人" />
      <section className="fy-section">
        <div className="fy-container">
          <Spin spinning={loading}>
            {albums.length === 0 ? (
              <Empty description="相册整理中" style={{ padding: "60px 0" }} />
            ) : (
              <Row gutter={[20, 20]}>
                {albums.map((a) => (
                  <Col xs={24} sm={12} lg={8} key={a.id}>
                    <div
                      className="fy-activity-card"
                      style={{ cursor: "pointer" }}
                      onClick={() => open(a)}
                    >
                      <div className="fy-activity-cover" style={{ height: 200 }}>
                        {a.cover_url ? (
                          <img src={a.cover_url} alt={a.title} />
                        ) : (
                          <svg className="mtn" viewBox="0 0 400 160" preserveAspectRatio="none">
                            <path d="M0 160 L90 70 L150 120 L230 50 L300 125 L400 90 L400 160 Z" fill="#fff" />
                          </svg>
                        )}
                      </div>
                      <div className="fy-activity-body">
                        <div className="fy-activity-title" style={{ marginTop: 0 }}>
                          {a.title}
                        </div>
                        <div className="fy-meta">
                          <span>{dayjs(a.taken_on).format("YYYY-MM-DD")}</span>
                          <span>{a.photo_count} 张</span>
                        </div>
                      </div>
                    </div>
                  </Col>
                ))}
              </Row>
            )}
          </Spin>
        </div>
      </section>

      <Modal
        open={!!detail}
        onCancel={() => setDetail(null)}
        footer={null}
        width={880}
        title={detail?.title}
      >
        <p style={{ color: "#6b7d72" }}>{detail?.intro}</p>
        <Image.PreviewGroup>
          <Row gutter={[10, 10]}>
            {(detail?.photos || []).map((p) => (
              <Col xs={12} sm={8} key={p.id}>
                <Image src={p.url} alt={p.caption} style={{ borderRadius: 8, objectFit: "cover", height: 150, width: "100%" }} />
              </Col>
            ))}
          </Row>
        </Image.PreviewGroup>
        {(detail?.photos || []).length === 0 && <Empty description="该相册还没有照片" />}
      </Modal>
    </>
  );
}