import { useCallback, useEffect, useState } from "react";
import {
  Button, Card, Col, Form, Input, Modal, Row, Select, Space, Table, Tag, message,
} from "antd";
import { DownloadOutlined, PlusOutlined, ReloadOutlined } from "@ant-design/icons";
import dayjs from "dayjs";
import client, { errMsg } from "../api/client";

const ROLE = [
  { label: "管理员", value: "admin", color: "red" },
  { label: "部门干事", value: "officer", color: "blue" },
  { label: "普通社员", value: "member", color: "green" },
];

export default function Members() {
  const [list, setList] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(false);
  const [depts, setDepts] = useState([]);
  const [filters, setFilters] = useState({});
  const [open, setOpen] = useState(false);
  const [form] = Form.useForm();

  const load = useCallback(() => {
    setLoading(true);
    client
      .get("/members/", { params: { ...filters, page, page_size: 10 } })
      .then((r) => {
        setList(r.data.results || []);
        setTotal(r.data.count || 0);
      })
      .finally(() => setLoading(false));
  }, [filters, page]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    client.get("/departments/").then((r) => setDepts(r.data.results || r.data)).catch(() => {});
  }, []);

  const exportExcel = async () => {
    try {
      const resp = await client.get("/members/export/", {
        params: filters,
        responseType: "blob",
      });
      const url = URL.createObjectURL(resp.data);
      const a = document.createElement("a");
      a.href = url;
      a.download = `峰云社社员名单-${dayjs().format("YYYYMMDD")}.xlsx`;
      a.click();
      URL.revokeObjectURL(url);
      message.success("已导出 Excel");
    } catch (e) {
      message.error("导出失败，请确认有导出权限");
    }
  };

  const create = async (values) => {
    try {
      await client.post("/members/", values);
      message.success("已创建社员账号");
      setOpen(false);
      form.resetFields();
      load();
    } catch (e) {
      message.error(errMsg(e));
    }
  };

  const resetPwd = (row) => {
    Modal.confirm({
      title: `重置 ${row.display_name} 的密码？`,
      content: "将生成随机密码并在弹窗中显示一次。",
      onOk: async () => {
        const { data } = await client.post(`/members/${row.id}/reset-password/`);
        Modal.success({
          title: "密码已重置",
          content: (
            <div>
              <p>
                账号：<b>{row.username}</b>
              </p>
              <p>
                新密码：<b>{data.password}</b>
              </p>
              <p style={{ color: "#c0392b" }}>请立刻转告本人，关闭后无法再次查看。</p>
            </div>
          ),
        });
      },
    });
  };

  return (
    <Card
      variant="borderless"
      title="社员管理"
      extra={
        <Space>
          <Button icon={<DownloadOutlined />} onClick={exportExcel}>
            导出 Excel
          </Button>
          <Button type="primary" icon={<PlusOutlined />} onClick={() => setOpen(true)}>
            新增社员
          </Button>
        </Space>
      }
    >
      <Row gutter={12} style={{ marginBottom: 16 }}>
        <Col xs={24} sm={8}>
          <Input.Search
            placeholder="姓名 / 学号 / 手机号"
            allowClear
            onSearch={(v) => {
              setFilters((f) => ({ ...f, keyword: v }));
              setPage(1);
            }}
          />
        </Col>
        <Col xs={12} sm={6}>
          <Select
            placeholder="部门"
            allowClear
            style={{ width: "100%" }}
            options={depts.map((d) => ({ label: d.name, value: d.id }))}
            onChange={(v) => {
              setFilters((f) => ({ ...f, department: v }));
              setPage(1);
            }}
          />
        </Col>
        <Col xs={12} sm={6}>
          <Select
            placeholder="角色"
            allowClear
            style={{ width: "100%" }}
            options={ROLE}
            onChange={(v) => {
              setFilters((f) => ({ ...f, role: v }));
              setPage(1);
            }}
          />
        </Col>
        <Col xs={24} sm={4}>
          <Button icon={<ReloadOutlined />} onClick={load}>
            刷新
          </Button>
        </Col>
      </Row>

      <Table
        rowKey="id"
        loading={loading}
        dataSource={list}
        scroll={{ x: 900 }}
        pagination={{
          current: page,
          total,
          pageSize: 10,
          onChange: setPage,
          showTotal: (t) => `共 ${t} 人`,
        }}
        columns={[
          { title: "姓名", dataIndex: "display_name", width: 90 },
          { title: "学号", dataIndex: "student_id", width: 120 },
          {
            title: "部门",
            dataIndex: "department_name",
            width: 110,
            render: (v) => v || <span style={{ color: "#bbb" }}>未分配</span>,
          },
          { title: "职务", dataIndex: "position", width: 100 },
          {
            title: "角色",
            dataIndex: "role",
            width: 110,
            render: (v, r) => {
              const item = ROLE.find((x) => x.value === v);
              return <Tag color={item?.color}>{r.role_display}</Tag>;
            },
          },
          { title: "学院", dataIndex: "college", width: 150, ellipsis: true },
          { title: "积分", dataIndex: "points", width: 70 },
          {
            title: "状态",
            dataIndex: "is_active",
            width: 80,
            render: (v) => (v ? <Tag color="green">正常</Tag> : <Tag>停用</Tag>),
          },
          {
            title: "操作",
            width: 110,
            fixed: "right",
            render: (_, row) => (
              <Button type="link" size="small" onClick={() => resetPwd(row)}>
                重置密码
              </Button>
            ),
          },
        ]}
      />

      <Modal
        title="新增社员"
        open={open}
        onCancel={() => setOpen(false)}
        footer={null}
        destroyOnClose
        width={640}
      >
        <Form form={form} layout="vertical" onFinish={create}>
          <Row gutter={14}>
            <Col span={12}>
              <Form.Item name="username" label="登录账号" rules={[{ required: true, message: "请填写账号" }]}>
                <Input placeholder="一般用学号" />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item name="password" label="初始密码" rules={[{ required: true, min: 6, message: "至少 6 位" }]}>
                <Input />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item name="real_name" label="姓名" rules={[{ required: true, message: "请填写姓名" }]}>
                <Input />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item name="student_id" label="学号">
                <Input />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item name="department" label="部门">
                <Select allowClear options={depts.map((d) => ({ label: d.name, value: d.id }))} />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item name="role" label="角色" initialValue="member">
                <Select options={ROLE.map((r) => ({ label: r.label, value: r.value }))} />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item name="phone" label="手机号">
                <Input />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item name="grade" label="年级">
                <Input placeholder="2025级" />
              </Form.Item>
            </Col>
          </Row>
          <Button type="primary" htmlType="submit" block>
            创建
          </Button>
        </Form>
      </Modal>
    </Card>
  );
}