const PHRASES = [
  "We'll explain it in words you understand.",
  "हम इसे आपकी भाषा में समझाएँगे।",
  "आम्ही ते तुमच्या भाषेत समजावून सांगू.",
  "سنشرح لك ذلك بلغتك.",
  "我们会用你的语言解释。",
  "Te lo explicaremos en tu idioma.",
];

export default function LanguageStrip() {
  return (
    <div className="language-strip" aria-hidden="true">
      <div className="language-strip-label">Coming with translation &amp; voice</div>
      {PHRASES.map((phrase, i) => (
        <div className="language-strip-phrase" key={i}>
          {phrase}
        </div>
      ))}
    </div>
  );
}
