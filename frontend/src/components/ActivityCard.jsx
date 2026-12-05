import { Link } from "react-router-dom";
import { Progress, Tag } from "antd";
import { CalendarOutlined, EnvironmentOutlined } from "@ant-design/icons";
import dayjs from "dayjs";

const CAT_COLOR = {
  hiking: "green",
  camping: "cyan",
  winter: "blue",
  climbing: "orange",
  training: "geekblue",
  meeting: "default",
  anniversary: "gold",
  other: "default",
};

const CAT_GRADIENT = {
  hiking: "linear-gradient(135deg,#0a5c30,#2f9e63)",
  camping: "linear-gradient(135deg,#134e4a,#3aa88f)",
  winter: "linear-gradient(135deg,#0b3d5c,#2f7fa8)",
  climbing: "linear-gradient(135deg,#5c3410,#c9862f)",
  training: "linear-gradient(135deg,#123a5c,#3a6ea8)",
  anniversary: "linear-gradient(135deg,#7a5a10,#d9a43c)",
  other: "linear-gradient(135deg,#0a6b34,#14a05a)",
};

export default function ActivityCard({ activity }) {
  const percent = activity.capacity
    ? Math.round((activity.approved_count / activity.capacity) * 100)
    : 0;

  return (
    <Link to={`/activities/${activity.id}`}>
      <div className="fy-activity-card">
        <div
          className="fy-activity-cover"
          style={
            activity.cover_url
              ? undefined
              : { background: CAT_GRADIENT[activity.category] || CAT_GRADIENT.other }
          }
        >
          {activity.cover_url ? (
            <img src={activity.cover_url} alt={activity.title} />
          ) : (
            <svg className="mtn" viewBox="0 0 400 160" preserveAspectRatio="none">
              <path d="M0 160 L90 60 L150 118 L220 40 L290 120 L350 70 L400 110 L400 160 Z" fill="#ffffff" />
            </svg>
          )}
        </div>
        <div className="fy-activity-body">
          <div>
            <Tag color={CAT_COLOR[activity.category] || "green"}>
              {activity.category_display}
            </Tag>
            <Tag bordered={false} color={activity.status === "published" ? "success" : "default"}>
              {activity.status_display}
            </Tag>
          </div>
          <div className="fy-activity-title">{activity.title}</div>
          <div className="fy-meta">
            <span>
              <CalendarOutlined /> {dayjs(activity.start_time).format("MM-DD HH:mm")}
            </span>
            <span>
              <EnvironmentOutlined /> {activity.location || "待定"}
            </span>
          </div>
          <div style={{ marginTop: 14 }}>
            <Progress
              percent={percent}
              size="small"
              strokeColor="#00873C"
              format={() => `${activity.approved_count}/${activity.capacity}`}
            />
          </div>
        </div>
      </div>
    </Link>
  );
}