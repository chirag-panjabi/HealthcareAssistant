import StampBadge from "../components/StampBadge";

const STAGES = [
  {
    title: "Text extraction",
    detail:
      "We read the handwriting and print on every upload so nothing in a prescription or report gets lost.",
    live: false,
  },
  {
    title: "Plain-language summary",
    detail:
      "AI turns clinical shorthand into a summary you can actually act on: what it's for, how to take it, what to watch for.",
    live: false,
  },
  {
    title: "Translation",
    detail:
      "Every summary is translated into the language you set on your profile, not just the one it was written in.",
    live: false,
  },
  {
    title: "Voice output",
    detail:
      "Have it read aloud, useful at the pharmacy counter, for a family member, or when reading small print is hard.",
    live: false,
  },
];

export default function Understand() {
  return (
    <div>
      <div className="page-header">
        <div className="page-eyebrow">02 &middot; How documents get explained</div>
        <h1>Understand</h1>
        <p className="page-sub">
          This is the pipeline every document will move through after upload. Text
          extraction is next in line &mdash; the rest follows in order.
        </p>
      </div>

      <div className="pipeline">
        {STAGES.map((stage, i) => (
          <div className="pipeline-stage" key={stage.title}>
            <div className="pipeline-index">{String(i + 1).padStart(2, "0")}</div>
            <div>
              <h3>{stage.title}</h3>
              <p>{stage.detail}</p>
            </div>
            <StampBadge live={stage.live}>{stage.live ? "Live" : "Coming soon"}</StampBadge>
          </div>
        ))}
      </div>
    </div>
  );
}
