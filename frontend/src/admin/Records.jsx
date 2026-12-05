import { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  Button, Card, Col, DatePicker, Empty, Form, Input, InputNumber, Modal, Popconfirm,
  Row, Segmented, Select, Space, Switch, Table, Tag, Tooltip, message,
} from "antd";
import {
  ArrowLeftOutlined, DeleteOutlined, DownloadOutlined, EditOutlined, PlusOutlined,
  ReloadOutlined, SwapOutlined,
} from "@ant-design/icons";
import dayjs from "dayjs";
import client, { errMsg } from "../api/client";
import { useAuth } from "../context/AuthContext.jsx";

export default function Records() {
  const { schemaId } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const [schemas, setSchemas] = useState([]);
  const [schema, setSchema] = useState(null);
  const [records, setRecords] = useState([]);
  const [members, setMembers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [view, setView] = useState("list");
  const [open, setOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form] = Form.useForm();

  const isManager = useMemo(() => {
    if (!schema) return false;
    return user?.role === "admin" || (user?.role === "officer" && user?.department === schema.department);
  }, [schema, user]);

  useEffect(() => {
    client.get("/record-schemas/?page_size=100").then((r) => setSchemas(r.data.results || [])).catch(() => {});
    client.get("/members/?page_size=200").then((r) => setMembers(r.data.results || [])).catch(() => {});
  }, []);

  const load = useCallback(() => {
    if (!schemaId) return;
    setLoading(true);
    Promise.all([
      client.get(`/record-schemas/${schemaId}/`),
      client.get(`/records/?schema=${schemaId}&page_size=200`),
    ])
      .then(([s, r]) => {
        setSchema(s.data);
        setView(s.data.default_view || "list");
        setRecords(r.data.results || []);
      })
      .catch((e) => message.error(errMsg(e, "记录加载失败")))
      .finally(() => setLoading(false));
  }, [schemaId]);

  useEffect(load, [load]);

  const memberMap = useMemo(() => {
    const map = {};
    members.forEach((m) => {
      map[m.id] = m.display_name || m.real_name || m.username;
    });
    return map;
  }, [members]);

  const statusMeta = useMemo(() => {
    const map = {};
    (schema?.flow || []).forEach((s) => {
      map[s.key] = s;
    });
    return map;
  }, [schema]);

  const renderValue = (field, value) => {
    if (value === undefined || value === null || value === "") return <span className="fy-muted">—</span>;
    if (field.type === "member") return memberMap[value] || `社员#${value}`;
    if (field.type === "boolean") return value ? "是" : "否";
    if (field.type === "select") {
      const opt = (field.options || []).find((o) => String(o.value) === String(value));
      return opt?.label || value;
    }
    if (field.type === "multiselect") {
      if (!Array.isArray(value)) return value;
      return value
        .map((v) => (field.options || []).find((o) => String(o.value) === String(v))?.label || v)
        .join("、");
    }
    return String(value);
  };

  const openForm = (row) => {
    setEditing(row || null);
    setOpen(true);
    setTimeout(() => {
      form.resetFields();
      if (row) {
        const values = {};
        (schema.fields || []).forEach((f) => {
          let v = (row.data || {})[f.key];
          if (f.type === "date" && v) v = dayjs(v);
          values[f.key] = v;
        });
        values.__status = row.status;
        form.setFieldsValue(values);
      } else {
        form.setFieldsValue({ __status: schema?.flow?.[0]?.key });
      }
    }, 0);
  };

  const save = async (values) => {
    const data = {};
    (schema.fields || []).forEach((f) => {
      let v = values[f.key];
      if (f.type === "date" && v) v = v.format("YYYY-MM-DD");
      if (v !== undefined && v !== null) data[f.key] = v;
    });
    const payload = { schema: schema.id, data, status: values.__status };
    try {
      if (editing) await client.patch(`/records/${editing.id}/`, payload);
      else await client.post("/records/", payload);
      message.success("已保存");
      setOpen(false);
      load();
    } catch (e) {
      message.error(errMsg(e));
    }
  };

  const transition = async (row, status) => {
    try {
      await client.post(`/records/${row.id}/transition/`, { status });
      message.success("状态已更新");
      load();
    } catch (e) {
      message.error(errMsg(e));
    }
  };

  const remove = async (row) => {
    try {
      await client.delete(`/records/${row.id}/`);
      message.success("已删除");
      load();
    } catch (e) {
      message.error(errMsg(e));
    }
  };

  const exportXlsx = async () => {
    try {
      const resp = await client.get(`/records/export/?schema=${schema.id}`, { responseType: "blob" });
      const url = window.URL.createObjectURL(new Blob([resp.data]));
      const a = document.createElement("a");
      a.href = url;
      a.download = `${schema.department_name}-${schema.name}.xlsx`;
      a.click();
      window.URL.revokeObjectURL(url);
    } catch (e) {
      message.error(errMsg(e, "导出失败"));
    }
  };

  if (!schemaId) {
    return (
      <Card title="选择一张表">
        {schemas.length === 0 ? (
          <Empty description="你所在的部门还没有自建表；负责人可以去「部门与模块」里建一张" />
        ) : (
          <Row gutter={[14, 14]}>
            {schemas.map((s) => (
              <Col xs={24} md={12} xl={8} key={s.id}>
                <div className="fy-module-card" onClick={() => navigate(`/admin/records/${s.id}`)}>
                  <div className="fy-module-icon">表</div>
                  <div>
                    <div className="fy-module-name">{s.name}</div>
                    <div className="fy-module-desc">
                      {s.intro || `${(s.fields || []).length} 个字段`} · {s.record_count} 条
                    </div>
                  </div>
                </div>
              </Col>
            ))}
          </Row>
        )}
      </Card>
    );
  }

  if (!schema) return <Card loading={loading} />;

  const columns = [
    {
      title: "标题",
      dataIndex: "title",
      fixed: "left",
      width: 200,
      render: (v, r) => (
        <a onClick={() => openForm(r)}>
          <b>{v}</b>
        </a>
      ),
    },
    ...(schema.fields || []).map((f) => ({
      title: f.label,
      key: f.key,
      render: (_, r) => renderValue(f, (r.data || {})[f.key]),
      ellipsis: true,
    })),
    {
      title: "状态",
      dataIndex: "status",
      width: 110,
      render: (v) => {
        const s = statusMeta[v];
        return <Tag color={s?.color || "default"}>{s?.label || v}</Tag>;
      },
    },
    {
      title: "更新时间",
      dataIndex: "updated_at",
      width: 150,
    },
    {
      title: "操作",
      width: 210,
      fixed: "right",
      render: (_, r) => (
        <Space size={2}>
          <Tooltip title="编辑">
            <Button size="small" icon={<EditOutlined />} onClick={() => openForm(r)} />
          </Tooltip>
          <Select
            size="small"
            style={{ width: 96 }}
            value={r.status}
            suffixIcon={<SwapOutlined />}
            options={(schema.flow || []).map((s) => ({ value: s.key, label: s.label }))}
            onChange={(v) => transition(r, v)}
          />
          <Popconfirm title="删除这条记录？" onConfirm={() => remove(r)}>
            <Button size="small" danger icon={<DeleteOutlined />} />
          </Popconfirm>
        </Space>
      ),
    },
  ];

  const board = (
    <Row gutter={12} wrap>
      {(schema.flow || []).map((s) => {
        const list = records.filter((r) => r.status === s.key);
        return (
          <Col xs={24} md={12} xl={6} key={s.key}>
            <div className="fy-board-col">
              <div className="fy-board-head">
                <Tag color={s.color}>{s.label}</Tag>
                <span className="fy-muted">{list.length}</span>
              </div>
              <Space direction="vertical" style={{ width: "100%" }} size={8}>
                {list.map((r) => (
                  <div key={r.id} className="fy-board-card" onClick={() => openForm(r)}>
                    <div style={{ fontWeight: 600 }}>{r.title}</div>
                    <div className="fy-muted" style={{ fontSize: 12.5 }}>
                      {(schema.fields || [])
                        .slice(1, 3)
                        .map((f) => valueText(f, (r.data || {})[f.key], memberMap))
                        .filter((v) => v)
                        .map((v, i) => (
                          <span key={i} style={{ marginRight: 8 }}>{v}</span>
                        ))}
                    </div>
                  </div>
                ))}
                {list.length === 0 && <div className="fy-muted" style={{ fontSize: 12.5 }}>空</div>}
              </Space>
            </div>
          </Col>
        );
      })}
    </Row>
  );

  return (
    <div>
      <Card style={{ marginBottom: 14 }}>
        <Row justify="space-between" align="middle" gutter={[10, 10]}>
          <Col>
            <Space>
              <Button icon={<ArrowLeftOutlined />} onClick={() => navigate("/admin/records")} />
              <span style={{ fontSize: 17, fontWeight: 700 }}>{schema.name}</span>
              <Tag>{schema.department_name}</Tag>
              <span className="fy-muted">{schema.intro}</span>
            </Space>
          </Col>
          <Col>
            <Space wrap>
              <Segmented
                value={view}
                onChange={setView}
                options={[
                  { value: "list", label: "列表" },
                  { value: "board", label: "看板" },
                ]}
              />
              <Button icon={<ReloadOutlined />} onClick={load} />
              <Button icon={<DownloadOutlined />} onClick={exportXlsx}>
                导出 Excel
              </Button>
              <Button type="primary" icon={<PlusOutlined />} onClick={() => openForm(null)}>
                新建记录
              </Button>
            </Space>
          </Col>
        </Row>
      </Card>

      <Card size="small">
        {view === "board" ? (
          board
        ) : (
          <Table
            rowKey="id"
            loading={loading}
            dataSource={records}
            columns={columns}
            scroll={{ x: "max-content" }}
            pagination={{ pageSize: 20, showSizeChanger: true }}
          />
        )}
      </Card>

      <Modal
        title={editing ? `编辑：${editing.title}` : `新建：${schema.name}`}
        open={open}
        onCancel={() => setOpen(false)}
        onOk={() => form.submit()}
        okText="保存"
        width={620}
        destroyOnClose
      >
        <Form form={form} layout="vertical" onFinish={save}>
          {(schema.fields || []).map((f) => (
            <Form.Item
              key={f.key}
              name={f.key}
              label={f.label}
              rules={f.required ? [{ required: true, message: `请填写${f.label}` }] : []}
            >
              {fieldInput(f, members)}
            </Form.Item>
          ))}
          <Form.Item name="__status" label="状态">
            <Select options={(schema.flow || []).map((s) => ({ value: s.key, label: s.label }))} />
          </Form.Item>
          {!editing && (
            <div className="fy-muted" style={{ fontSize: 12.5 }}>
              新记录默认落在流程的第一步，之后由负责人推进。
            </div>
          )}
        </Form>
      </Modal>
    </div>
  );
}

function valueText(field, value, memberMap) {
  if (value === undefined || value === null || value === "") return "";
  if (field.type === "member") return memberMap[value] || `社员#${value}`;
  if (field.type === "boolean") return value ? "是" : "否";
  if (field.type === "select") {
    const opt = (field.options || []).find((o) => String(o.value) === String(value));
    return opt?.label || String(value);
  }
  if (field.type === "multiselect") {
    if (!Array.isArray(value)) return String(value);
    return value
      .map((v) => (field.options || []).find((o) => String(o.value) === String(v))?.label || v)
      .join("、");
  }
  return String(value);
}

function fieldInput(field, members) {
  const opts = (field.options || []).map((o) => ({ value: o.value, label: o.label }));
  switch (field.type) {
    case "textarea":
      return <Input.TextArea rows={3} maxLength={500} showCount />;
    case "number":
      return <InputNumber style={{ width: "100%" }} />;
    case "date":
      return <DatePicker style={{ width: "100%" }} />;
    case "select":
      return <Select options={opts} allowClear placeholder="选择" />;
    case "multiselect":
      return <Select mode="multiple" options={opts} allowClear placeholder="可多选" />;
    case "member":
      return (
        <Select
          showSearch
          allowClear
          optionFilterProp="label"
          options={members.map((m) => ({ value: m.id, label: m.display_name || m.username }))}
          placeholder="选择社员"
        />
      );
    case "boolean":
      return <Switch checkedChildren="是" unCheckedChildren="否" />;
    default:
      return <Input maxLength={120} />;
  }
}