import { useCallback, useEffect, useState } from "react";
import { Button, Card, Modal, Segmented, Space, Table, Tag, message } from "antd";
import dayjs from "dayjs";
import client, { errMsg } from "../api/client";

const STATUS = {
  pending: ["待审批", "orange"],
  approved: ["已通过", "green"],
  rejected: ["未通过", "default"],
};

export default function ApplicationsAdmin() {
  const [list, setList] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [status, setStatus] = useState("pending");
  const [detail, setDetail] = useState(null);

  const load = useCallback(() => {
    client
      .get("/applications/", { params: { status, page, page_size: 10 } })
      .then((r) => {
        setList(r.data.results || []);
        setTotal(r.data.count || 0);
      })
      .catch(() => {});
  }, [status, page]);

  useEffect(() => {
    load();
  }, [load]);

  const approve = (row) => {
    Modal.confirm({
      title: `通过 ${row.name} 的入社申请？`,
      content: "系统会自动创建账号（账号为学号）并生成初始密码。",
      onOk: async () => {
        try {
          const { data } = await client.post(`/applications/${row.id}/approve/`, {});
          Modal.success({
            title: "已通过，账号已创建",
            content: (
              <div>
                <p>账号：<b>{data.username}</b></p>
                <p>初始密码：<b>{data.initial_password}</b></p>
                <p style={{ color: "#c0392b" }}>请转告本人，首次登录后需修改密码。</p>
              </div>
            ),
          });
          load();
        } catch (e) {
          message.error(errMsg(e));
        }
      },
    });
  };

  const reject = (row) => {
    Modal.confirm({
      title: `不通过 ${row.name} 的申请？`,
      onOk: async () => {
        try {
          await client.post(`/applications/${row.id}/reject/`, { note: "暂不符合本次招新要求" });
          message.success("已处理");
          load();
        } catch (e) {
          message.error(errMsg(e));
        }
      },
    });
  };

  return (
    <Card variant="borderless" title="入社审批">
      <Segmented
        style={{ marginBottom: 16 }}
        value={status}
        onChange={(v) => {
          setStatus(v);
          setPage(1);
        }}
        options={[
          { label: "待审批", value: "pending" },
          { label: "已通过", value: "approved" },
          { label: "未通过", value: "rejected" },
        ]}
      />

      <Table
        rowKey="id"
        dataSource={list}
        pagination={{ current: page, total, pageSize: 10, onChange: setPage }}
        columns={[
          { title: "姓名", dataIndex: "name", width: 90 },
          { title: "学号", dataIndex: "student_id", width: 120 },
          { title: "学院", dataIndex: "college", width: 140, ellipsis: true },
          { title: "意向部门", dataIndex: "department_name", width: 110 },
          { title: "手机号", dataIndex: "phone", width: 120 },
          {
            title: "提交时间",
            dataIndex: "created_at",
            width: 120,
            render: (v) => dayjs(v).format("MM-DD HH:mm"),
          },
          {
            title: "状态",
            dataIndex: "status",
            width: 90,
            render: (v) => <Tag color={STATUS[v]?.[1]}>{STATUS[v]?.[0]}</Tag>,
          },
          {
            title: "操作",
            width: 170,
            render: (_, r) => (
              <Space size={2}>
                <Button size="small" type="link" onClick={() => setDetail(r)}>
                  详情
                </Button>
                {r.status === "pending" && (
                  <>
                    <Button size="small" type="link" onClick={() => approve(r)}>
                      通过
                    </Button>
                    <Button size="small" type="link" danger onClick={() => reject(r)}>
                      拒绝
                    </Button>
                  </>
                )}
              </Space>
            ),
          },
        ]}
      />

      <Modal open={!!detail} onCancel={() => setDetail(null)} footer={null} title="申请详情">
        {detail && (
          <div style={{ lineHeight: 2 }}>
            <p><b>姓名：</b>{detail.name}（{detail.student_id}）</p>
            <p><b>学院/年级：</b>{detail.college} {detail.grade}</p>
            <p><b>联系方式：</b>{detail.phone} {detail.email}</p>
            <p><b>意向部门：</b>{detail.department_name || "未选择"}</p>
            <p><b>户外经历：</b>{detail.outdoor_exp || "无"}</p>
            <p><b>申请理由：</b>{detail.reason || "无"}</p>
            {detail.review_note && <p><b>审批意见：</b>{detail.review_note}</p>}
          </div>
        )}
      </Modal>
    </Card>
  );
}