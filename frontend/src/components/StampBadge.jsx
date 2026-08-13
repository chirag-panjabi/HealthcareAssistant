export default function StampBadge({ live, children }) {
  return <span className={`stamp ${live ? "is-live" : "is-soon"}`}>{children}</span>;
}
