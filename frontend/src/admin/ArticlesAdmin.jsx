import { useCallback, useEffect, useState } from "react";
import {
  Button, Card, Form, Input, Modal, Popconfirm, Select, Space, Switch, Table, Tag, message,
} from "antd";
import { PlusOutlined } from "@ant-design/icons";
import dayjs from "dayjs";
import client, { errMsg } from "../api/client";
import ImageUploader from "../components/ImageUploader";

const CATEGORY = [
  { label: "社团新闻", value: "news" },
  { label: "通知公告", value: "notice" },
  { label: "活动回顾", value: "review" },
  { label: "安全须知", value: "safety" },
  { label: "社庆专题", value: "anniversary" },
];

export default function ArticlesAdmin() {
  const [list, setList] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [open, setOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form] = Form.useForm();

  const load = useCallback(() => {
    client
      .get("/articles/", { params: { page, page_size: 10 } })
      .then((r) => {
        setList(r.data.results || []);
        setTotal(r.data.count || 0);
      })
      .catch(() => {});
  }, [page]);

  useEffect(() => {
    load();
  }, [load]);

  const openEdit = (row) => {
    setEditing(row || null);
    setOpen(true);
    setTimeout(() => {
      form.resetFields();
      if (row) form.setFieldsValue(row);
      else form.setFieldsValue({ category: "news", is_published: true, is_pinned: false });
    }, 0);
  };

  const save = async (values) => {
    try {
      if (editing) await client.patch(`/articles/${editing.id}/`, values);
      else await client.post("/articles/", values);
      message.success("已保存");
      setOpen(false);
      load();
    } catch (e) {
      message.error(errMsg(e));
    }
  };

  const remove = async (row) => {
    try {
      await client.delete(`/articles/${row.id}/`);
      message.success("已删除");
      load();
    } catch (e) {
      message.error(errMsg(e));
    }
  };

  return (
    <Card
      variant="borderless"
      title="内容管理"
      extra={
        <Button type="primary" icon={<PlusOutlined />} onClick={() => openEdit(null)}>
          新建文章
        </Button>
      }
    >
      <Table
        rowKey="id"
        dataSource={list}
        pagination={{ current: page, total, pageSize: 10, onChange: setPage }}
        columns={[
          { title: "标题", dataIndex: "title", ellipsis: true },
          {
            title: "栏目",
            dataIndex: "category_display",
            width: 110,
            render: (v) => <Tag color="green">{v}</Tag>,
          },
          {
            title: "发布",
            dataIndex: "published_at",
            width: 120,
            render: (v, r) => dayjs(v || r.created_at).format("YYYY-MM-DD"),
          },
          { title: "阅读", dataIndex: "views", width: 80 },
          {
            title: "状态",
            width: 120,
            render: (_, r) => (
              <Space size={4}>
                {r.is_pinned && <Tag color="gold">置顶</Tag>}
                {!r.is_published && <Tag>草稿</Tag>}
              </Space>
            ),
          },
          {
            title: "操作",
            width: 140,
            render: (_, r) => (
              <Space size={2}>
                <Button size="small" type="link" onClick={() => openEdit(r)}>
                  编辑
                </Button>
                <Popconfirm title="确认删除？" onConfirm={() => remove(r)}>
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
        title={editing ? "编辑文章" : "新建文章"}
        open={open}
        onCancel={() => setOpen(false)}
        footer={null}
        width={720}
        destroyOnClose
      >
        <Form form={form} layout="vertical" onFinish={save}>
          <Form.Item name="title" label="标题" rules={[{ required: true, message: "请填写标题" }]}>
            <Input />
          </Form.Item>
          <Space size={12}>
            <Form.Item name="category" label="栏目" style={{ width: 160 }}>
              <Select options={CATEGORY} />
            </Form.Item>
            <Form.Item name="is_published" label="发布" valuePropName="checked">
              <Switch />
            </Form.Item>
            <Form.Item name="is_pinned" label="置顶" valuePropName="checked">
              <Switch />
            </Form.Item>
            <Form.Item name="author_name" label="署名" style={{ width: 180 }}>
              <Input placeholder="如：峰云社宣传部" />
            </Form.Item>
          </Space>
          <Form.Item name="summary" label="摘要">
            <Input.TextArea rows={2} />
          </Form.Item>
          <Form.Item name="cover" label="封面图">
            <ImageUploader kind="articles" tip="建议 16:9，用于列表卡片；不上传则使用默认渐变封面" />
          </Form.Item>
          <Form.Item name="content" label="正文（支持 HTML）" rules={[{ required: true, message: "请填写正文" }]}>
            <Input.TextArea rows={8} placeholder="<p>正文段落</p>" />
          </Form.Item>
          <Button type="primary" htmlType="submit" block>
            保存
          </Button>
        </Form>
      </Modal>
    </Card>
  );
}