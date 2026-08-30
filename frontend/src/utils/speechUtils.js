// Client-side Web Speech API utility with regional Indian language support

const LANGUAGE_CODE_MAP = {
  Hindi: "hi-IN",
  Marathi: "mr-IN",
  Gujarati: "gu-IN",
  Bengali: "bn-IN",
  Telugu: "te-IN",
  Tamil: "ta-IN",
  Kannada: "kn-IN",
  Malayalam: "ml-IN",
  Punjabi: "pa-IN",
  Bhojpuri: "hi-IN",
  Odia: "or-IN",
  Assamese: "as-IN",
  Urdu: "ur-IN",
  English: "en-IN",
  Spanish: "es-ES",
};

// Localized vocabulary for natural medicine narration
const REGIONAL_VOCAB = {
  Hindi: {
    intro: "आपके दवाइयों का समय और विवरण इस प्रकार है",
    medPrefix: "दवा नंबर",
    dose: "मात्रा",
    morning: "सुबह",
    afternoon: "दोपहर",
    night: "रात",
    timing: "लेने का समय",
    beforeFood: "खाली पेट या खाने से पहले लें",
    afterFood: "खाना खाने के बाद लें",
    withFood: "खाने के साथ लें",
    duration: "अवधि",
    purpose: "उपयोग",
    closing: "कृपया डॉक्टर के निर्देश अनुसार ही दवाइयाँ लें।",
  },
  Marathi: {
    intro: "तुमच्या औषधांचे वेळापत्रक पुढीलप्रमाणे आहे",
    medPrefix: "औषध क्रमांक",
    dose: "प्रमाण",
    morning: "सकाळी",
    afternoon: "दुपारी",
    night: "रात्री",
    timing: "घेण्याची वेळ",
    beforeFood: "जेवणापूर्वी किंवा उपाशीपोटी घ्या",
    afterFood: "जेवणानंतर घ्या",
    withFood: "जेवणासोबत घ्या",
    duration: "कालावधी",
    purpose: "वापर",
    closing: "कृपया डॉक्टरांच्या सल्ल्यानुसारच औषधे घ्या.",
  },
  Gujarati: {
    intro: "તમારી દવાઓનો સમય અને વિગત આ મુજબ છે",
    medPrefix: "દવા નંબર",
    dose: "માત્રા",
    morning: "સવારે",
    afternoon: "બપોરે",
    night: "રાત્રે",
    timing: "લેવાનો સમય",
    beforeFood: "જમ્યા પહેલા અથવા ખાલી પેટે લો",
    afterFood: "જમ્યા પછી લો",
    withFood: "જમવાની સાથે લો",
    duration: "સમયગાળો",
    purpose: "ઉપયોગ",
    closing: "કૃપા કરીને ડૉક્ટરની સલાહ મુજબ જ દવાઓ લો.",
  },
  Bengali: {
    intro: "আপনার ওষুধের সময়সূচী নিচে দেওয়া হলো",
    medPrefix: "ওষুধ নম্বর",
    dose: "পরিমাণ",
    morning: "সকালে",
    afternoon: "দুপুরে",
    night: "রাতে",
    timing: "খাওয়ার সময়",
    beforeFood: "খাওয়ার আগে বা খালি পেটে খান",
    afterFood: "খাওয়ার পরে খান",
    withFood: "খাবারের সাথে খান",
    duration: "সময়কাল",
    purpose: "ব্যবহার",
    closing: "দয়া করে ডাক্তারের নির্দেশ অনুসারে ওষুধ সেবন করুন।",
  },
  Telugu: {
    intro: "మీ మందుల సమయ పట్టిక మరియు వివరాలు",
    medPrefix: "మందు సంఖ్య",
    dose: "మోతాదు",
    morning: "ఉదయం",
    afternoon: "మధ్యాహ్నం",
    night: "రాత్రి",
    timing: "తీసుకునే సమయం",
    beforeFood: "భోజనానికి ముందు లేదా ఖాళీ కడుపుతో తీసుకోండి",
    afterFood: "భోజనం తర్వాత తీసుకోండి",
    withFood: "ఆహారంతో పాటు తీసుకోండి",
    duration: "కాలవ్యవధి",
    purpose: "ఉపయోగం",
    closing: "దయచేసి డాక్టర్ సూచనల మేరకే మందులు వాడండి.",
  },
  Tamil: {
    intro: "உங்கள் மருந்து அட்டவணை விவரங்கள்",
    medPrefix: "மருந்து எண்",
    dose: "அளவு",
    morning: "காலை",
    afternoon: "மதியம்",
    night: "இரவு",
    timing: "சாப்பிடும் நேரம்",
    beforeFood: "சாப்பாட்டிற்கு முன் அல்லது வெறும் வயிற்றில் சாப்பிடவும்",
    afterFood: "சாப்பாட்டிற்கு பின் சாப்பிடவும்",
    withFood: "உணவுடன் சேர்த்து சாப்பிடவும்",
    duration: "கால அளவு",
    purpose: "பயன்பாடு",
    closing: "மருத்துவர் ஆலோசனையின்படி மருந்துகளை உட்கொள்ளவும்.",
  },
};

/**
 * Check if the browser supports SpeechSynthesis
 */
export function isSpeechSupported() {
  return typeof window !== "undefined" && "speechSynthesis" in window;
}

/**
 * Strips markdown symbols, asterisks, URLs, and visual emojis from text
 * so the speech synthesizer reads smoothly without awkward characters.
 */
export function sanitizeTextForSpeech(text) {
  if (!text) return "";

  let cleaned = text
    // Remove markdown bold/italic
    .replace(/\*\*(.*?)\*\*/g, "$1")
    .replace(/\*(.*?)\*/g, "$1")
    .replace(/__(.*?)__/g, "$1")
    .replace(/_(.*?)_/g, "$1")
    // Remove markdown headers and bullets
    .replace(/^#+\s+/gm, "")
    .replace(/^[-*]\s+/gm, "")
    // Remove emojis and common UI icons
    .replace(
      /[\u{1F600}-\u{1F64F}\u{1F300}-\u{1F5FF}\u{1F680}-\u{1F6FF}\u{1F700}-\u{1F77F}\u{1F780}-\u{1F7FF}\u{1F800}-\u{1F8FF}\u{1F900}-\u{1F9FF}\u{1FA00}-\u{1FA6F}\u{1FA70}-\u{1FAFF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}]/gu,
      ""
    )
    // Replace multiple newlines or spaces with single space
    .replace(/\n+/g, ". ")
    .replace(/\s{2,}/g, " ")
    .trim();

  return cleaned;
}

/**
 * Generate natural spoken text for the medication timetable in Hindi / Marathi / Gujarati / English etc.
 */
export function generateMedicationSpeechText(medications = [], lang = "Hindi") {
  if (!medications || medications.length === 0) return "";

  const vocab = REGIONAL_VOCAB[lang] || REGIONAL_VOCAB.Hindi;
  const isEnglish = lang === "English" || lang === "Spanish";

  if (!isEnglish) {
    const medSentences = medications.map((med, idx) => {
      const parts = [];
      parts.push(`${vocab.medPrefix} ${idx + 1}: ${med.name}`);
      if (med.dosage) parts.push(`${vocab.dose}: ${med.dosage}`);

      const timings = [];
      if (med.timing?.morning) timings.push(vocab.morning);
      if (med.timing?.afternoon) timings.push(vocab.afternoon);
      if (med.timing?.night) timings.push(vocab.night);
      if (timings.length > 0) parts.push(`${vocab.timing}: ${timings.join(", ")}`);

      if (med.meal_instruction === "before_food") {
        parts.push(vocab.beforeFood);
      } else if (med.meal_instruction === "after_food") {
        parts.push(vocab.afterFood);
      } else if (med.meal_instruction === "with_food") {
        parts.push(vocab.withFood);
      }

      if (med.duration) parts.push(`${vocab.duration}: ${med.duration}`);
      if (med.purpose_or_notes) parts.push(`${vocab.purpose}: ${med.purpose_or_notes}`);

      return parts.join(". ");
    });

    return `${vocab.intro}: ${medSentences.join(". ")}. ${vocab.closing}`;
  }

  // English fallback
  const medSentences = medications.map((med, idx) => {
    const parts = [];
    parts.push(`Medicine number ${idx + 1}: ${med.name}`);
    if (med.dosage) parts.push(`Dosage: ${med.dosage}`);

    const timings = [];
    if (med.timing?.morning) timings.push("Morning");
    if (med.timing?.afternoon) timings.push("Afternoon");
    if (med.timing?.night) timings.push("Night");
    if (timings.length > 0) parts.push(`Timing: ${timings.join(", ")}`);

    if (med.meal_instruction === "before_food") {
      parts.push("Take before meals on empty stomach");
    } else if (med.meal_instruction === "after_food") {
      parts.push("Take after meals");
    } else if (med.meal_instruction === "with_food") {
      parts.push("Take with food");
    }

    if (med.duration) parts.push(`Duration: ${med.duration}`);
    if (med.purpose_or_notes) parts.push(`Purpose: ${med.purpose_or_notes}`);

    return parts.join(". ");
  });

  return `Here is your prescribed medicine schedule: ${medSentences.join(". ")}. Please take your medicines strictly as advised by your doctor.`;
}

/**
 * Split text into reasonable sentence chunks to prevent browser synthesis timeout on long text
 */
export function splitIntoSentences(text, maxChars = 220) {
  if (!text) return [];
  const rawSentences = text.match(/[^.!?।\n]+[.!?।\n]+|[^.!?।\n]+$/g) || [text];
  const chunks = [];
  let currentChunk = "";

  for (const s of rawSentences) {
    const cleanS = s.trim();
    if (!cleanS) continue;

    if ((currentChunk + " " + cleanS).length > maxChars && currentChunk.trim()) {
      chunks.push(currentChunk.trim());
      currentChunk = cleanS;
    } else {
      currentChunk = currentChunk ? `${currentChunk} ${cleanS}` : cleanS;
    }
  }

  if (currentChunk.trim()) {
    chunks.push(currentChunk.trim());
  }

  return chunks;
}

// Persistent reference to prevent Chromium GC audio cancellation bug
const activeUtterancesRef = [];
let activeChunkIndex = 0;
let textChunks = [];
let speechQueueActive = false;

/**
 * Stops any active speech synthesis
 */
export function stopSpeaking() {
  if (!isSpeechSupported()) return;
  speechQueueActive = false;
  activeUtterancesRef.length = 0;
  window.speechSynthesis.cancel();
}

/**
 * Pauses active speech synthesis
 */
export function pauseSpeaking() {
  if (!isSpeechSupported()) return;
  window.speechSynthesis.pause();
}

/**
 * Resumes paused speech synthesis
 */
export function resumeSpeaking() {
  if (!isSpeechSupported()) return;
  window.speechSynthesis.resume();
}

/**
 * Checks if browser speech synthesis is currently speaking
 */
export function isSpeaking() {
  return isSpeechSupported() && (window.speechSynthesis.speaking || speechQueueActive);
}

/**
 * Helper to select the most compatible voice and language tag
 */
function resolveVoiceAndLanguage(targetLangCode) {
  if (!isSpeechSupported()) return { voice: null, lang: targetLangCode };

  const voices = window.speechSynthesis.getVoices() || [];
  const primaryTag = targetLangCode.split("-")[0].toLowerCase();

  // 1. Exact match by BCP-47 tag (e.g. "hi-IN", "mr-IN", "gu-IN", "bn-IN", "ta-IN")
  let matched = voices.find(
    (v) => v.lang && (v.lang.toLowerCase() === targetLangCode.toLowerCase() || v.lang.replace("_", "-").toLowerCase() === targetLangCode.toLowerCase())
  );

  // 2. Primary language subtag match (e.g. "mr", "gu", "bn", "ta", "te")
  if (!matched) {
    matched = voices.find((v) => v.lang && v.lang.toLowerCase().startsWith(primaryTag));
  }

  // 3. Fallback to another Indian voice (e.g. "hi-IN", "en-IN", "bn-IN")
  if (!matched) {
    matched = voices.find(
      (v) => v.lang && (v.lang.toLowerCase().includes("hi") || v.lang.toLowerCase().includes("in") || v.lang.toLowerCase().includes("india"))
    );
  }

  // 4. Fallback to system default voice or first available voice
  if (!matched && voices.length > 0) {
    matched = voices.find((v) => v.default) || voices[0];
  }

  // CRITICAL FIX: If we matched a voice, use that voice's language tag so the browser synthesizer
  // does not silently abort due to a language tag mismatch.
  const effectiveLang = matched ? matched.lang : targetLangCode;
  return { voice: matched, lang: effectiveLang };
}

/**
 * Speaks the provided text in the target language with chunking, read-along tracking, and GC prevention
 */
export function speakText(
  rawText,
  languageName = "Hindi",
  {
    rate = 0.85,
    pitch = 1.0,
    onStart = () => {},
    onEnd = () => {},
    onPause = () => {},
    onResume = () => {},
    onError = () => {},
    onChunkStart = () => {},
  } = {}
) {
  if (!isSpeechSupported()) {
    onError(new Error("Speech synthesis is not supported in this browser."));
    return;
  }

  // Stop previous speech and clear paused lock in Chromium
  stopSpeaking();
  try {
    window.speechSynthesis.resume();
  } catch {
    // ignore resume error
  }

  const cleanText = sanitizeTextForSpeech(rawText);
  if (!cleanText) {
    onEnd();
    return;
  }

  const targetLangCode = LANGUAGE_CODE_MAP[languageName] || "hi-IN";
  textChunks = splitIntoSentences(cleanText, 180);
  activeChunkIndex = 0;
  speechQueueActive = true;

  const { voice, lang } = resolveVoiceAndLanguage(targetLangCode);

  function speakNextChunk() {
    if (!speechQueueActive || activeChunkIndex >= textChunks.length) {
      speechQueueActive = false;
      activeUtterancesRef.length = 0;
      onEnd();
      return;
    }

    const chunk = textChunks[activeChunkIndex];
    const utterance = new SpeechSynthesisUtterance(chunk);
    // Keep reference in array to prevent GC in Chrome/Edge
    activeUtterancesRef.push(utterance);

    utterance.lang = lang;
    utterance.rate = rate;
    utterance.pitch = pitch;
    if (voice) utterance.voice = voice;

    utterance.onstart = () => {
      if (activeChunkIndex === 0) onStart();
      onChunkStart(activeChunkIndex, chunk);
    };

    utterance.onpause = () => onPause();
    utterance.onresume = () => onResume();

    utterance.onend = () => {
      activeChunkIndex++;
      speakNextChunk();
    };

    utterance.onerror = (e) => {
      if (e.error === "canceled" || e.error === "interrupted") {
        speechQueueActive = false;
        activeUtterancesRef.length = 0;
        onEnd();
      } else {
        speechQueueActive = false;
        activeUtterancesRef.length = 0;
        onError(e);
      }
    };

    // Ensure audio pipeline is not in paused state
    try {
      window.speechSynthesis.resume();
    } catch {
      // ignore
    }

    window.speechSynthesis.speak(utterance);
  }

  // Immediate start (no blocking on onvoiceschanged)
  speakNextChunk();
}

/**
 * Check if the browser supports SpeechRecognition (Speech-to-Text)
 */
export function isSpeechRecognitionSupported() {
  return (
    typeof window !== "undefined" &&
    ("SpeechRecognition" in window || "webkitSpeechRecognition" in window)
  );
}

/**
 * Starts real-time voice speech recognition in the target regional language.
 * Returns a controller with a .stop() method.
 */
export function startSpeechRecognition({
  language = "Hindi",
  onResult = () => {},
  onInterim = () => {},
  onError = () => {},
  onEnd = () => {},
} = {}) {
  if (!isSpeechRecognitionSupported()) {
    onError(
      new Error(
        "Speech recognition is not supported in this browser. Please use Google Chrome, Edge, or Safari."
      )
    );
    return null;
  }

  const SpeechRecognitionClass =
    window.SpeechRecognition || window.webkitSpeechRecognition;
  const recognition = new SpeechRecognitionClass();

  const langCode = LANGUAGE_CODE_MAP[language] || "hi-IN";
  recognition.lang = langCode;
  recognition.continuous = false;
  recognition.interimResults = true;
  recognition.maxAlternatives = 1;

  recognition.onresult = (event) => {
    let interimTranscript = "";
    let finalTranscript = "";

    for (let i = event.resultIndex; i < event.results.length; ++i) {
      const transcript = event.results[i][0].transcript;
      if (event.results[i].isFinal) {
        finalTranscript += transcript;
      } else {
        interimTranscript += transcript;
      }
    }

    if (interimTranscript) {
      onInterim(interimTranscript);
    }
    if (finalTranscript) {
      onResult(finalTranscript);
    }
  };

  recognition.onerror = (event) => {
    onError(event);
  };

  recognition.onend = () => {
    onEnd();
  };

  try {
    recognition.start();
  } catch (err) {
    onError(err);
  }

  return {
    stop: () => {
      try {
        recognition.stop();
      } catch {}
    },
    abort: () => {
      try {
        recognition.abort();
      } catch {}
    },
  };
}
