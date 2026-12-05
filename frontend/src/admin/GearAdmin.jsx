import { useCallback, useEffect, useState } from "react";
import {
  Button, Card, DatePicker, Form, Input, InputNumber, Modal, Popconfirm,
  Select, Space, Table, Tabs, Tag, message,
} from "antd";
import { DownloadOutlined, PlusOutlined } from "@ant-design/icons";
import dayjs from "dayjs";
import client, { errMsg } from "../api/client";
import ImageUploader from "../components/ImageUploader";

const CATEGORY = [
  ["tent", "帐篷"], ["sleeping", "睡袋/防潮垫"], ["pack", "背包"],
  ["pole", "登山杖"], ["crampon", "冰爪/冰镐"], ["helmet", "头盔"],
  ["rope", "绳索/安全带"], ["stove", "炉具/锅具"], ["light", "头灯/照明"],
  ["other", "其他"],
].map(([value, label]) => ({ value, label }));

const LOAN_STATUS = {
  borrowed: ["借出中", "green"],
  returned: ["已归还", "default"],
  overdue: ["已超期", "red"],
  damaged: ["损坏赔付", "orange"],
  lost: ["遗失", "red"],
};

export default function GearAdmin() {
  const [gears, setGears] = useState([]);
  const [loans, setLoans] = useState([]);
  const [members, setMembers] = useState([]);
  const [gearOpen, setGearOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [borrowOpen, setBorrowOpen] = useState(false);
  const [borrowTarget, setBorrowTarget] = useState(null);
  const [gearForm] = Form.useForm();
  const [borrowForm] = Form.useForm();

  const load = useCallback(() => {
    client.get("/gears/?page_size=200").then((r) => setGears(r.data.results || [])).catch(() => {});
    client
      .get("/gear-loans/?page_size=200")
      .then((r) => setLoans(r.data.results || []))
      .catch(() => {});
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const openGear = (row) => {
    setEditing(row || null);
    setGearOpen(true);
    setTimeout(() => {
      gearForm.resetFields();
      if (row) gearForm.setFieldsValue(row);
      else gearForm.setFieldsValue({ quantity_total: 1, quantity_available: 1, status: "normal" });
    }, 0);
  };

  const saveGear = async (values) => {
    try {
      if (editing) await client.patch(`/gears/${editing.id}/`, values);
      else await client.post("/gears/", values);
      message.success("已保存");
      setGearOpen(false);
      load();
    } catch (e) {
      message.error(errMsg(e));
    }
  };

  const openBorrow = async (gear) => {
    setBorrowTarget(gear);
    setBorrowOpen(true);
    setTimeout(() => borrowForm.resetFields(), 0);
    if (members.length === 0) {
      const { data } = await client.get("/members/?page_size=200");
      setMembers(data.results || []);
    }
  };

  const borrow = async (values) => {
    try {
      await client.post("/gear-loans/borrow/", {
        gear: borrowTarget.id,
        user: values.user,
        quantity: values.quantity,
        due_date: values.due_date.format("YYYY-MM-DD"),
        deposit: values.deposit || 0,
      });
      message.success("已登记借出");
      setBorrowOpen(false);
      load();
    } catch (e) {
      message.error(errMsg(e));
    }
  };

  const giveBack = (row) => {
    Modal.confirm({
      title: `确认 ${row.user_name} 归还「${row.gear_name}」？`,
      content: "如装备有损坏，请在备注中说明，系统会按损坏处理。",
      onOk: async () => {
        try {
          await client.post(`/gear-loans/${row.id}/give_back/`, {});
          message.success("已归还入库");
          load();
        } catch (e) {
          message.error(errMsg(e));
        }
      },
    });
  };

  const exportLoans = async () => {
    const resp = await client.get("/gear-loans/export/", { responseType: "blob" });
    const url = URL.createObjectURL(resp.data);
    const a = document.createElement("a");
    a.href = url;
    a.download = `峰云社装备借还明细-${dayjs().format("YYYYMMDD")}.xlsx`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <Card variant="borderless" title="装备管理">
      <Tabs
        items={[
          {
            key: "stock",
            label: "装备台账",
            children: (
              <>
                <div style={{ textAlign: "right", marginBottom: 12 }}>
                  <Button type="primary" icon={<PlusOutlined />} onClick={() => openGear(null)}>
                    新增装备
                  </Button>
                </div>
                <Table
                  rowKey="id"
                  dataSource={gears}
                  scroll={{ x: 900 }}
                  pagination={{ pageSize: 10 }}
                  columns={[
                    { title: "装备", dataIndex: "name", width: 160 },
                    { title: "类别", dataIndex: "category_display", width: 110 },
                    { title: "品牌 / 型号", width: 160, render: (_, r) => `${r.brand || ""} ${r.model || ""}` },
                    {
                      title: "可借 / 总数",
                      width: 120,
                      render: (_, r) => (
                        <Tag color={r.quantity_available ? "green" : "red"}>
                          {r.quantity_available}/{r.quantity_total}
                        </Tag>
                      ),
                    },
                    { title: "存放位置", dataIndex: "location", width: 150 },
                    { title: "责任人", dataIndex: "keeper", width: 90 },
                    {
                      title: "操作",
                      width: 180,
                      render: (_, r) => (
                        <Space size={2}>
                          <Button size="small" type="link" disabled={!r.quantity_available} onClick={() => openBorrow(r)}>
                            借出
                          </Button>
                          <Button size="small" type="link" onClick={() => openGear(r)}>
                            编辑
                          </Button>
                        </Space>
                      ),
                    },
                  ]}
                />
              </>
            ),
          },
          {
            key: "loans",
            label: "借还记录",
            children: (
              <>
                <div style={{ textAlign: "right", marginBottom: 12 }}>
                  <Button icon={<DownloadOutlined />} onClick={exportLoans}>
                    导出明细
                  </Button>
                </div>
                <Table
                  rowKey="id"
                  dataSource={loans}
                  scroll={{ x: 900 }}
                  pagination={{ pageSize: 10 }}
                  columns={[
                    { title: "装备", dataIndex: "gear_name", width: 150 },
                    { title: "借用人", dataIndex: "user_name", width: 90 },
                    { title: "数量", dataIndex: "quantity", width: 70 },
                    { title: "借出", dataIndex: "borrow_date", width: 110 },
                    { title: "应还", dataIndex: "due_date", width: 110 },
                    {
                      title: "状态",
                      width: 110,
                      render: (_, r) => (
                        <Tag color={r.is_overdue ? "red" : LOAN_STATUS[r.status]?.[1]}>
                          {r.is_overdue ? "已超期" : LOAN_STATUS[r.status]?.[0]}
                        </Tag>
                      ),
                    },
                    {
                      title: "操作",
                      width: 100,
                      render: (_, r) =>
                        ["borrowed", "overdue"].includes(r.status) || (r.status === "borrowed") ? (
                          <Button size="small" type="link" onClick={() => giveBack(r)}>
                            归还
                          </Button>
                        ) : null,
                    },
                  ]}
                />
              </>
            ),
          },
        ]}
      />

      <Modal title={editing ? "编辑装备" : "新增装备"} open={gearOpen} onCancel={() => setGearOpen(false)} footer={null}>
        <Form form={gearForm} layout="vertical" onFinish={saveGear}>
          <Form.Item name="name" label="装备名称" rules={[{ required: true, message: "请填写名称" }]}>
            <Input />
          </Form.Item>
          <Space size={12} style={{ display: "flex", flexWrap: "wrap" }}>
            <Form.Item name="category" label="类别" style={{ width: 160 }}>
              <Select options={CATEGORY} />
            </Form.Item>
            <Form.Item name="quantity_total" label="总数量" style={{ width: 110 }}>
              <InputNumber min={1} style={{ width: "100%" }} />
            </Form.Item>
            <Form.Item name="quantity_available" label="可借数量" style={{ width: 110 }}>
              <InputNumber min={0} style={{ width: "100%" }} />
            </Form.Item>
          </Space>
          <Space size={12} style={{ display: "flex", flexWrap: "wrap" }}>
            <Form.Item name="brand" label="品牌" style={{ width: 170 }}>
              <Input />
            </Form.Item>
            <Form.Item name="model" label="型号/规格" style={{ width: 190 }}>
              <Input />
            </Form.Item>
            <Form.Item name="unit_value" label="单价" style={{ width: 110 }}>
              <InputNumber min={0} style={{ width: "100%" }} />
            </Form.Item>
          </Space>
          <Space size={12} style={{ display: "flex", flexWrap: "wrap" }}>
            <Form.Item name="location" label="存放位置" style={{ width: 220 }}>
              <Input />
            </Form.Item>
            <Form.Item name="keeper" label="责任人" style={{ width: 140 }}>
              <Input />
            </Form.Item>
            <Form.Item name="status" label="状态" style={{ width: 130 }}>
              <Select
                options={[
                  { label: "可借", value: "normal" },
                  { label: "维修中", value: "repair" },
                  { label: "已报废", value: "scrapped" },
                ]}
              />
            </Form.Item>
          </Space>
          <Form.Item name="image" label="装备照片">
            <ImageUploader kind="gear" tip="用于借还时核对，建议正方形" />
          </Form.Item>
          <Button type="primary" htmlType="submit" block>
            保存
          </Button>
        </Form>
      </Modal>

      <Modal
        title={borrowTarget ? `借出：${borrowTarget.name}（可借 ${borrowTarget.quantity_available}）` : ""}
        open={borrowOpen}
        onCancel={() => setBorrowOpen(false)}
        footer={null}
      >
        <Form form={borrowForm} layout="vertical" onFinish={borrow}>
          <Form.Item name="user" label="借用人" rules={[{ required: true, message: "请选择借用人" }]}>
            <Select
              showSearch
              optionFilterProp="label"
              options={members.map((m) => ({ label: `${m.display_name}(${m.student_id || m.username})`, value: m.id }))}
            />
          </Form.Item>
          <Space size={12}>
            <Form.Item name="quantity" label="数量" initialValue={1} rules={[{ required: true }]}>
              <InputNumber min={1} max={borrowTarget?.quantity_available || 1} />
            </Form.Item>
            <Form.Item name="due_date" label="应归还日期" rules={[{ required: true, message: "请选择日期" }]}>
              <DatePicker />
            </Form.Item>
            <Form.Item name="deposit" label="押金(元)" initialValue={0}>
              <InputNumber min={0} />
            </Form.Item>
          </Space>
          <Button type="primary" htmlType="submit" block>
            确认借出
          </Button>
        </Form>
      </Modal>
    </Card>
  );
}