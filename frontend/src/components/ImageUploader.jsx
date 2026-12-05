import { useState } from "react";
import { Button, Space, Upload, message } from "antd";
import { DeleteOutlined, UploadOutlined } from "@ant-design/icons";
import client, { errMsg } from "../api/client";

/**
 * 后台通用的单图上传。
 * value 存的是相对路径（articles/202612/ab12cd.png），预览走 /media/<path>，
 * 这样表单提交时后端能直接校验并保存，不必处理 multipart。
 */
export default function ImageUploader({
  value,
  onChange,
  kind = "misc",
  width = 160,
  height = 110,
  tip = "支持 jpg / png / webp，不超过 10MB",
}) {
  const [busy, setBusy] = useState(false);

  const preview = value
    ? value.startsWith("http") || value.startsWith("/")
      ? value
      : `/media/${value}`
    : "";

  const doUpload = async ({ file, onSuccess, onError }) => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("kind", kind);
    setBusy(true);
    try {
      const resp = await client.post("/upload/", fd);
      onChange?.(resp.data.path);
      onSuccess?.(resp.data);
      message.success("图片已上传");
    } catch (e) {
      onError?.(e);
      message.error(errMsg(e, "上传失败"));
    } finally {
      setBusy(false);
    }
  };

  const remove = () => onChange?.("");

  return (
    <div className="fy-uploader">
      {preview ? (
        <Space direction="vertical" size={8}>
          <img
            src={preview}
            alt="预览"
            style={{
              width,
              height,
              objectFit: "cover",
              borderRadius: 8,
              border: "1px solid #e6e8ec",
              display: "block",
            }}
          />
          <Space size={8}>
            <Upload
              accept="image/*"
              showUploadList={false}
              customRequest={doUpload}
              disabled={busy}
            >
              <Button size="small" icon={<UploadOutlined />} loading={busy}>
                替换
              </Button>
            </Upload>
            <Button size="small" danger icon={<DeleteOutlined />} onClick={remove}>
              移除
            </Button>
          </Space>
        </Space>
      ) : (
        <Upload accept="image/*" showUploadList={false} customRequest={doUpload} disabled={busy}>
          <Button icon={<UploadOutlined />} loading={busy}>
            上传图片
          </Button>
        </Upload>
      )}
      {tip && <div className="fy-uploader-tip">{tip}</div>}
    </div>
  );
}