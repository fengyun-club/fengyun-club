import { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import {
  Button, Card, Col, Divider, Empty, Form, Input, Modal, Popconfirm, Row, Segmented,
  Select, Space, Switch, Table, Tabs, Tag, Tooltip, message,
} from "antd";
import {
  DeleteOutlined, EditOutlined, ExperimentOutlined, PlusOutlined, ReloadOutlined,
} from "@ant-design/icons";
import client, { errMsg } from "../api/client";

const VIEW_OPTIONS = [
  { value: "list", label: "列表" },
  { value: "board", label: "看板" },
  { value: "calendar", label: "日历" },
];

const FLOW_COLORS = ["gold", "blue", "green", "purple", "default"];

export default function Departments() {
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const [depts, setDepts] = useState([]);
  const [deptId, setDeptId] = useState(Number(params.get("dept")) || null);
  const [catalog, setCatalog] = useState([]);
  const [installed, setInstalled] = useState([]);
  const [schemas, setSchemas] = useState([]);
  const [fieldTypes, setFieldTypes] = useState([]);
  const [loading, setLoading] = useState(false);
  const [schemaOpen, setSchemaOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [templates, setTemplates] = useState([]);
  const [form] = Form.useForm();

  useEffect(() => {
    client.get("/departments/?page_size=50").then((r) => {
      const list = r.data.results || r.data || [];
      setDepts(list);
      if (!deptId && list.length) setDeptId(list[0].id);
    });
    client.get("/module-catalog/").then((r) => {
      setCatalog(r.data.modules || []);
      setFieldTypes(r.data.field_types || []);
    }).catch(() => {});
    client.get("/record-schemas/templates/").then((r) => setTemplates(r.data || [])).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const loadDept = useCallback((id) => {
    if (!id) return;
    setLoading(true);
    Promise.all([
      client.get(`/dept-modules/?department=${id}&page_size=100`),
      client.get(`/record-schemas/?department=${id}&page_size=100`),
    ])
      .then(([m, s]) => {
        setInstalled(m.data.results || []);
        setSchemas(s.data.results || []);
      })
      .catch((e) => message.error(errMsg(e, "部门配置加载失败")))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (deptId) {
      setParams({ dept: deptId });
      loadDept(deptId);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [deptId]);

  const installedMap = useMemo(() => {
    const map = {};
    installed.forEach((m) => {
      map[m.module_key] = m;
    });
    return map;
  }, [installed]);

  const toggleModule = async (module, checked) => {
    const exist = installedMap[module.key];
    try {
      if (exist) {
        await client.patch(`/dept-modules/${exist.id}/`, { enabled: checked });
      } else if (checked) {
        await client.post("/dept-modules/", {
          department: deptId,
          module_key: module.key,
          visible_to: "dept",
        });
      }
      message.success(checked ? `已给该部门装上「${module.name}」` : `已关闭「${module.name}」`);
      loadDept(deptId);
    } catch (e) {
      message.error(errMsg(e));
    }
  };

  const openSchema = (row) => {
    setEditing(row || null);
    setSchemaOpen(true);
    setTimeout(() => {
      form.resetFields();
      if (row) {
        form.setFieldsValue({
          name: row.name,
          intro: row.intro,
          default_view: row.default_view,
          fields: (row.fields || []).map((f) => ({
            ...f,
            options_text: (f.options || []).map((o) => o.label).join("、"),
          })),
          flow: (row.flow || []).map((s) => ({ label: s.label })),
        });
      } else {
        form.setFieldsValue({
          default_view: "list",
          fields: [{ label: "", type: "text", required: false }],
          flow: [{ label: "待处理" }, { label: "已完成" }],
        });
      }
    }, 0);
  };

  const applyTemplate = (tplName) => {
    const tpl = templates.find((t) => t.name === tplName);
    if (!tpl) return;
    form.setFieldsValue({
      name: tpl.name,
      intro: tpl.intro,
      default_view: tpl.default_view,
      fields: (tpl.fields || []).map((f) => ({
        ...f,
        options_text: (f.options || []).map((o) => o.label).join("、"),
      })),
      flow: (tpl.flow || []).map((s) => ({ label: s.label })),
    });
  };

  const saveSchema = async (values) => {
    const fields = (values.fields || []).map((f, idx) => {
      const options = (f.options_text || "")
        .split(/[、,，]/)
        .map((s) => s.trim())
        .filter(Boolean)
        .map((label) => ({ value: label, label }));
      return {
        key: (f.key || `f${idx + 1}`).trim(),
        label: (f.label || "").trim(),
        type: f.type || "text",
        required: !!f.required,
        options,
      };
    });
    const flow = (values.flow || []).map((s, idx) => ({
      key: s.key || `s${idx + 1}`,
      label: (s.label || "").trim() || `状态${idx + 1}`,
      color: FLOW_COLORS[idx % FLOW_COLORS.length],
    }));
    const payload = {
      department: deptId,
      name: values.name.trim(),
      intro: values.intro || "",
      default_view: values.default_view,
      fields,
      flow,
    };
    try {
      if (editing) await client.patch(`/record-schemas/${editing.id}/`, payload);
      else await client.post("/record-schemas/", payload);
      message.success("已保存");
      setSchemaOpen(false);
      loadDept(deptId);
    } catch (e) {
      message.error(errMsg(e));
    }
  };

  const removeSchema = async (row) => {
    try {
      await client.delete(`/record-schemas/${row.id}/`);
      message.success("已删除");
      loadDept(deptId);
    } catch (e) {
      message.error(errMsg(e));
    }
  };

  const deptOptions = depts.map((d) => ({ value: d.id, label: d.name }));
  const current = depts.find((d) => d.id === deptId);

  const modulePanel = (
    <Row gutter={[14, 14]}>
      {catalog.map((m) => {
        const exist = installedMap[m.key];
        const on = exist?.enabled;
        return (
          <Col xs={24} md={12} xl={8} key={m.key}>
            <div className={`fy-market-card ${on ? "is-on" : ""}`}>
              <div className="fy-market-head">
                <div>
                  <div className="fy-market-name">{m.name}</div>
                  <Tag style={{ marginTop: 6 }}>{m.category_label}</Tag>
                  {!m.ready && <Tag color="default">建设中</Tag>}
                </div>
                <Switch
                  checked={!!on}
                  onChange={(v) => toggleModule(m, v)}
                  disabled={!m.ready && !on}
                />
              </div>
              <div className="fy-market-desc">{m.desc}</div>
              {exist && (
                <Select
                  size="small"
                  value={exist.visible_to}
                  style={{ marginTop: 10, width: "100%" }}
                  options={[
                    { value: "dept", label: "仅本部门可见" },
                    { value: "all", label: "全体社员可见" },
                    { value: "leader", label: "仅负责人可见" },
                  ]}
                  onChange={async (v) => {
                    try {
                      await client.patch(`/dept-modules/${exist.id}/`, { visible_to: v });
                      message.success("可见范围已更新");
                      loadDept(deptId);
                    } catch (e) {
                      message.error(errMsg(e));
                    }
                  }}
                />
              )}
            </div>
          </Col>
        );
      })}
    </Row>
  );

  const schemaPanel = (
    <Card
      size="small"
      title="这个部门自建的表"
      extra={
        <Space>
          <Tooltip title="从常用模板开始，改两下就能用">
            <Select
              placeholder="用模板新建"
              size="small"
              style={{ width: 150 }}
              value={null}
              options={templates.map((t) => ({ value: t.name, label: t.name }))}
              onChange={(v) => {
                setEditing(null);
                setSchemaOpen(true);
                setTimeout(() => applyTemplate(v), 0);
              }}
            />
          </Tooltip>
          <Button type="primary" size="small" icon={<PlusOutlined />} onClick={() => openSchema(null)}>
            新建一张表
          </Button>
        </Space>
      }
    >
      <Table
        rowKey="id"
        dataSource={schemas}
        pagination={false}
        scroll={{ x: 760 }}
        locale={{ emptyText: <Empty description="还没有自建表，建一张试试" image={Empty.PRESENTED_IMAGE_SIMPLE} /> }}
        columns={[
          { title: "表名", dataIndex: "name", render: (v, r) => <a onClick={() => navigate(`/admin/records/${r.id}`)}>{v}</a> },
          { title: "说明", dataIndex: "intro", ellipsis: true },
          { title: "字段", render: (_, r) => (r.fields || []).length },
          { title: "记录", dataIndex: "record_count" },
          {
            title: "状态流",
            render: (_, r) => (
              <Space size={4} wrap>
                {(r.flow || []).map((s) => (
                  <Tag key={s.key} color={s.color}>{s.label}</Tag>
                ))}
              </Space>
            ),
          },
          {
            title: "操作",
            width: 150,
            render: (_, r) => (
              <Space size={4}>
                <Button size="small" icon={<EditOutlined />} onClick={() => openSchema(r)} />
                <Popconfirm title={`删除「${r.name}」及其全部记录？`} onConfirm={() => removeSchema(r)}>
                  <Button size="small" danger icon={<DeleteOutlined />} />
                </Popconfirm>
              </Space>
            ),
          },
        ]}
      />
    </Card>
  );

  return (
    <div>
      <Card style={{ marginBottom: 16 }}>
        <Space wrap>
          <span className="fy-muted">给哪个部门配：</span>
          <Select
            style={{ width: 200 }}
            value={deptId}
            options={deptOptions}
            onChange={setDeptId}
            placeholder="选择部门"
          />
          {current && <Tag color="green">当前部门：{current.name}</Tag>}
          <Button icon={<ReloadOutlined />} onClick={() => loadDept(deptId)}>
            刷新
          </Button>
          <span className="fy-muted" style={{ fontSize: 12.5 }}>
            模块是装上去的，不是写死在菜单里；装完部门成员的工作台就多一块。
          </span>
        </Space>
      </Card>

      <Tabs
        items={[
          { key: "market", label: "模块市场", children: loading ? <Card loading /> : modulePanel },
          { key: "schemas", label: "自建记录表", children: loading ? <Card loading /> : schemaPanel },
        ]}
      />

      <Modal
        title={editing ? `编辑：${editing.name}` : "新建一张自建表"}
        open={schemaOpen}
        onCancel={() => setSchemaOpen(false)}
        onOk={() => form.submit()}
        width={760}
        okText="保存"
        destroyOnClose
      >
        <Form form={form} layout="vertical" onFinish={saveSchema}>
          <Row gutter={12}>
            <Col span={12}>
              <Form.Item name="name" label="表名" rules={[{ required: true, message: "起个名字" }]}>
                <Input placeholder="例：赞助跟进表" maxLength={40} />
              </Form.Item>
            </Col>
            <Col span={8}>
              <Form.Item name="intro" label="一句话说明">
                <Input placeholder="这张表用来管什么" maxLength={120} />
              </Form.Item>
            </Col>
            <Col span={4}>
              <Form.Item name="default_view" label="默认视图">
                <Select options={VIEW_OPTIONS} />
              </Form.Item>
            </Col>
          </Row>

          <Divider orientation="left" plain>
            字段（最多 12 个，够用就行）
          </Divider>
          <Form.List name="fields">
            {(fields, { add, remove }) => (
              <>
                {fields.map((field) => (
                  <Row gutter={8} key={field.key} align="middle" style={{ marginBottom: 8 }}>
                    <Col span={6}>
                      <Form.Item name={[field.name, "label"]} noStyle rules={[{ required: true, message: "填名称" }]}>
                        <Input placeholder="字段名（例：赞助商）" size="small" />
                      </Form.Item>
                    </Col>
                    <Col span={5}>
                      <Form.Item name={[field.name, "type"]} noStyle>
                        <Select size="small" options={fieldTypes} style={{ width: "100%" }} />
                      </Form.Item>
                    </Col>
                    <Col span={8}>
                      <Form.Item name={[field.name, "options_text"]} noStyle>
                        <Input size="small" placeholder="选项，用、分隔（仅单选/多选）" />
                      </Form.Item>
                    </Col>
                    <Col span={3}>
                      <Form.Item name={[field.name, "required"]} valuePropName="checked" noStyle>
                        <Switch size="small" checkedChildren="必填" unCheckedChildren="选填" />
                      </Form.Item>
                    </Col>
                    <Col span={2}>
                      <Button size="small" danger type="text" icon={<DeleteOutlined />} onClick={() => remove(field.name)} />
                    </Col>
                  </Row>
                ))}
                <Button
                  size="small"
                  type="dashed"
                  icon={<PlusOutlined />}
                  onClick={() => add({ type: "text", required: false })}
                  disabled={fields.length >= 12}
                >
                  加一个字段
                </Button>
              </>
            )}
          </Form.List>

          <Divider orientation="left" plain>
            状态流（按顺序，最多 5 步）
          </Divider>
          <Form.List name="flow">
            {(fields, { add, remove }) => (
              <>
                {fields.map((field, idx) => (
                  <Space key={field.key} style={{ marginBottom: 8 }}>
                    <Tag color={FLOW_COLORS[idx % FLOW_COLORS.length]}>{idx + 1}</Tag>
                    <Form.Item name={[field.name, "label"]} noStyle>
                      <Input size="small" placeholder="状态名（例：已签约）" style={{ width: 200 }} />
                    </Form.Item>
                    <Button size="small" type="text" danger icon={<DeleteOutlined />} onClick={() => remove(field.name)} />
                  </Space>
                ))}
                <Button
                  size="small"
                  type="dashed"
                  icon={<PlusOutlined />}
                  onClick={() => add({})}
                  disabled={fields.length >= 5}
                >
                  加一个状态
                </Button>
              </>
            )}
          </Form.List>
        </Form>
      </Modal>
    </div>
  );
}