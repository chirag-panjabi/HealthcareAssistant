import StampBadge from "../components/StampBadge";

const STAGES = [
  {
    title: "Multimodal text & handwriting extraction",
    detail:
      "Gemini Multimodal Vision reads doctor handwriting and printed lab reports accurately so nothing gets lost.",
    live: true,
  },
  {
    title: "Plain-language summary & schedule",
    detail:
      "AI turns clinical shorthand and Latin abbreviations into a clear daily schedule (morning, afternoon, night, food instructions).",
    live: true,
  },
  {
    title: "Rural & local language translation",
    detail:
      "Every explanation is translated into colloquial rural languages (Hindi, Marathi, Telugu, Bengali, Gujarati, Bhojpuri, etc.) for easy understanding.",
    live: true,
  },
  {
    title: "Voice output (read aloud)",
    detail:
      "Have the instructions read aloud, useful at the pharmacy counter or for elders when reading small print is hard.",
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
