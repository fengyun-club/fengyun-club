export default function PageBanner({ title, desc, children }) {
  return (
    <section className="fy-page-banner">
      <svg
        viewBox="0 0 1440 120"
        preserveAspectRatio="none"
        style={{ position: "absolute", bottom: 0, left: 0, width: "100%", height: 90, opacity: 0.18 }}
      >
        <path d="M0 120 L220 40 L380 92 L560 20 L720 88 L900 34 L1080 96 L1240 46 L1440 110 L1440 120 Z" fill="#ffffff" />
      </svg>
      <div className="fy-container" style={{ position: "relative", zIndex: 2 }}>
        <h1>{title}</h1>
        {desc && <p>{desc}</p>}
        {children}
      </div>
    </section>
  );
}