import { useCallback, useEffect, useState } from "react";
import {
  Button, Card, DatePicker, Drawer, Form, Input, InputNumber, Modal, Popconfirm,
  Select, Space, Switch, Table, Tag, message,
} from "antd";
import { DownloadOutlined, PlusOutlined } from "@ant-design/icons";
import dayjs from "dayjs";
import client, { errMsg } from "../api/client";
import ImageUploader from "../components/ImageUploader";

const CATEGORY = [
  { label: "徒步", value: "hiking" },
  { label: "露营", value: "camping" },
  { label: "冬训", value: "winter" },
  { label: "攀岩", value: "climbing" },
  { label: "日常训练", value: "training" },
  { label: "社庆", value: "anniversary" },
  { label: "其他", value: "other" },
];

const STATUS = [
  { label: "草稿", value: "draft" },
  { label: "报名中", value: "published" },
  { label: "报名截止", value: "closed" },
  { label: "已结束", value: "finished" },
  { label: "已取消", value: "cancelled" },
];

const REG_STATUS = {
  pending: ["待审核", "default"],
  approved: ["已通过", "green"],
  waitlist: ["候补", "orange"],
  checked_in: ["已签到", "blue"],
  cancelled: ["已取消", "default"],
  rejected: ["未通过", "red"],
};

export default function ActivitiesAdmin() {
  const [list, setList] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(false);
  const [open, setOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [regs, setRegs] = useState(null);
  const [regLoading, setRegLoading] = useState(false);
  const [form] = Form.useForm();

  const load = useCallback(() => {
    setLoading(true);
    client
      .get("/activities/", { params: { page, page_size: 10 } })
      .then((r) => {
        setList(r.data.results || []);
        setTotal(r.data.count || 0);
      })
      .finally(() => setLoading(false));
  }, [page]);

  useEffect(() => {
    load();
  }, [load]);

  const openEdit = (row) => {
    setEditing(row || null);
    setOpen(true);
    setTimeout(() => {
      form.resetFields();
      if (row) {
        form.setFieldsValue({
          ...row,
          start_time: dayjs(row.start_time),
          end_time: row.end_time ? dayjs(row.end_time) : null,
          signup_deadline: row.signup_deadline ? dayjs(row.signup_deadline) : null,
        });
      } else {
        form.setFieldsValue({ status: "draft", capacity: 30, difficulty: 2, risk_level: "low", need_waiver: true, points_reward: 5 });
      }
    }, 0);
  };

  const save = async (values) => {
    const payload = {
      ...values,
      start_time: values.start_time?.toISOString(),
      end_time: values.end_time?.toISOString() || null,
      signup_deadline: values.signup_deadline?.toISOString() || null,
    };
    delete payload.id;
    delete payload.approved_count;
    delete payload.cover_url;
    delete payload.route_name;
    delete payload.days_left;
    try {
      if (editing) {
        await client.patch(`/activities/${editing.id}/`, payload);
      } else {
        await client.post("/activities/", payload);
      }
      message.success("已保存");
      setOpen(false);
      load();
    } catch (e) {
      message.error(errMsg(e));
    }
  };

  const remove = async (row) => {
    try {
      await client.delete(`/activities/${row.id}/`);
      message.success("已删除");
      load();
    } catch (e) {
      message.error(errMsg(e));
    }
  };

  const openRegs = async (row) => {
    setRegs({ activity: row, items: [] });
    setRegLoading(true);
    try {
      const { data } = await client.get("/registrations/", { params: { activity: row.id, page_size: 200 } });
      setRegs({ activity: row, items: data.results || [] });
    } finally {
      setRegLoading(false);
    }
  };

  const review = async (reg, status) => {
    try {
      await client.post(`/registrations/${reg.id}/review/`, { status });
      message.success("已处理");
      openRegs(regs.activity);
    } catch (e) {
      message.error(errMsg(e));
    }
  };

  const checkin = async (reg) => {
    try {
      const { data } = await client.post(
        `/activities/${regs.activity.id}/checkin/${reg.id}/`
      );
      message.success(data.detail);
      openRegs(regs.activity);
    } catch (e) {
      message.error(errMsg(e));
    }
  };

  const exportRegs = async () => {
    try {
      const resp = await client.get(`/activities/${regs.activity.id}/export/`, {
        responseType: "blob",
      });
      const url = URL.createObjectURL(resp.data);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${regs.activity.title}-报名名单.xlsx`;
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      message.error("导出失败，请确认有导出权限");
    }
  };

  return (
    <Card
      variant="borderless"
      title="活动管理"
      extra={
        <Button type="primary" icon={<PlusOutlined />} onClick={() => openEdit(null)}>
          发布活动
        </Button>
      }
    >
      <Table
        rowKey="id"
        loading={loading}
        dataSource={list}
        scroll={{ x: 1000 }}
        pagination={{ current: page, total, pageSize: 10, onChange: setPage }}
        columns={[
          { title: "活动名称", dataIndex: "title", width: 240, ellipsis: true },
          { title: "类型", dataIndex: "category_display", width: 90 },
          {
            title: "开始时间",
            dataIndex: "start_time",
            width: 150,
            render: (v) => dayjs(v).format("YYYY-MM-DD HH:mm"),
          },
          { title: "地点", dataIndex: "location", width: 140, ellipsis: true },
          {
            title: "报名",
            width: 100,
            render: (_, r) => `${r.approved_count}/${r.capacity}`,
          },
          {
            title: "状态",
            dataIndex: "status_display",
            width: 100,
            render: (v, r) => (
              <Tag color={r.status === "published" ? "green" : "default"}>{v}</Tag>
            ),
          },
          {
            title: "操作",
            width: 220,
            fixed: "right",
            render: (_, r) => (
              <Space size={4}>
                <Button size="small" type="link" onClick={() => openRegs(r)}>
                  报名名单
                </Button>
                <Button size="small" type="link" onClick={() => openEdit(r)}>
                  编辑
                </Button>
                <Popconfirm title="确认删除该活动？" onConfirm={() => remove(r)}>
                  <Button size="small" type="link" danger>
                    删除
                  </Button>
                </Popconfirm>
              </Space>
            ),
          },
        ]}
      />

      <Modal
        title={editing ? "编辑活动" : "发布活动"}
        open={open}
        onCancel={() => setOpen(false)}
        footer={null}
        width={760}
        destroyOnClose
      >
        <Form form={form} layout="vertical" onFinish={save}>
          <Form.Item name="title" label="活动名称" rules={[{ required: true, message: "请填写名称" }]}>
            <Input />
          </Form.Item>
          <Space size={12} style={{ display: "flex", flexWrap: "wrap" }}>
            <Form.Item name="category" label="类型" initialValue="hiking" style={{ width: 140 }}>
              <Select options={CATEGORY} />
            </Form.Item>
            <Form.Item name="start_time" label="开始时间" rules={[{ required: true, message: "请选择时间" }]}>
              <DatePicker showTime style={{ width: 190 }} />
            </Form.Item>
            <Form.Item name="end_time" label="结束时间">
              <DatePicker showTime style={{ width: 190 }} />
            </Form.Item>
            <Form.Item name="signup_deadline" label="报名截止">
              <DatePicker showTime style={{ width: 190 }} />
            </Form.Item>
          </Space>
          <Space size={12} style={{ display: "flex", flexWrap: "wrap" }}>
            <Form.Item name="location" label="活动地点" style={{ width: 220 }}>
              <Input />
            </Form.Item>
            <Form.Item name="gathering" label="集合地点" style={{ width: 220 }}>
              <Input />
            </Form.Item>
            <Form.Item name="capacity" label="人数上限" style={{ width: 120 }}>
              <InputNumber min={1} style={{ width: "100%" }} />
            </Form.Item>
            <Form.Item name="difficulty" label="难度 1-5" style={{ width: 110 }}>
              <InputNumber min={1} max={5} style={{ width: "100%" }} />
            </Form.Item>
            <Form.Item name="risk_level" label="风险等级" style={{ width: 120 }}>
              <Select
                options={[
                  { label: "低风险", value: "low" },
                  { label: "中风险", value: "medium" },
                  { label: "高风险", value: "high" },
                ]}
              />
            </Form.Item>
            <Form.Item name="status" label="状态" style={{ width: 130 }}>
              <Select options={STATUS} />
            </Form.Item>
            <Form.Item name="points_reward" label="完赛积分" style={{ width: 110 }}>
              <InputNumber min={0} style={{ width: "100%" }} />
            </Form.Item>
            <Form.Item name="need_waiver" label="需签免责" valuePropName="checked">
              <Switch />
            </Form.Item>
          </Space>
          <Form.Item name="summary" label="一句话简介">
            <Input />
          </Form.Item>
          <Form.Item name="cover" label="活动封面">
            <ImageUploader kind="activities" tip="不上传则按活动类型显示默认渐变封面" />
          </Form.Item>
          <Form.Item name="gear_required" label="装备要求">
            <Input.TextArea rows={2} />
          </Form.Item>
          <Form.Item name="risk_note" label="风险提示">
            <Input.TextArea rows={2} />
          </Form.Item>
          <Form.Item name="content" label="活动详情（支持 HTML）">
            <Input.TextArea rows={4} />
          </Form.Item>
          <Button type="primary" htmlType="submit" block>
            保存
          </Button>
        </Form>
      </Modal>

      <Drawer
        open={!!regs}
        onClose={() => setRegs(null)}
        width={760}
        title={regs ? `${regs.activity.title} · 报名名单` : ""}
        extra={
          <Button icon={<DownloadOutlined />} onClick={exportRegs}>
            导出名单
          </Button>
        }
      >
        <Table
          rowKey="id"
          size="small"
          loading={regLoading}
          dataSource={regs?.items || []}
          pagination={false}
          columns={[
            { title: "姓名", dataIndex: "user_name", width: 80 },
            { title: "学号", dataIndex: "student_id", width: 110 },
            { title: "部门", dataIndex: "department", width: 90 },
            {
              title: "状态",
              dataIndex: "status",
              width: 90,
              render: (v) => (
                <Tag color={REG_STATUS[v]?.[1]}>{REG_STATUS[v]?.[0] || v}</Tag>
              ),
            },
            {
              title: "紧急联系人",
              width: 120,
              render: (_, r) => `${r.emergency_contact || "-"} ${r.emergency_phone || ""}`,
            },
            {
              title: "操作",
              render: (_, r) => (
                <Space size={2}>
                  {r.status === "pending" && (
                    <>
                      <Button size="small" type="link" onClick={() => review(r, "approved")}>
                        通过
                      </Button>
                      <Button size="small" type="link" danger onClick={() => review(r, "rejected")}>
                        拒绝
                      </Button>
                    </>
                  )}
                  {["approved", "waitlist"].includes(r.status) && (
                    <Button size="small" type="link" onClick={() => checkin(r)}>
                      签到
                    </Button>
                  )}
                  {r.status === "checked_in" && <span style={{ color: "#8a9a90" }}>已签到</span>}
                </Space>
              ),
            },
          ]}
        />
      </Drawer>
    </Card>
  );
}